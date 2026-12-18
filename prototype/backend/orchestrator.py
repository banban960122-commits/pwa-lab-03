"""五大智能体的简化编排：判分(Tester) → BKT 掌握度(Analyst) → events → FSRS → 错题本(Tutor) → 知识卡片(Curator)。

关键：submit_answer 在 _answer_lock 内先查 answer_dedup，命中直接返回上次响应并带 duplicate: true。
"""
import json
import os
import threading
import time

from storage import Storage

KG = json.load(open(os.path.join(os.path.dirname(__file__), "kg_math.json"), encoding="utf-8"))
NODE_MAP = {n["id"]: n for n in KG["nodes"]}


class Orchestrator:
    def __init__(self):
        self.store = Storage()
        self._answer_lock = threading.RLock()

    def path(self, learner_id):
        mastery = self.store.all_mastery(learner_id)
        out = []
        for n in KG["nodes"]:
            m = mastery.get(n["id"], 0.30)
            out.append({"node_id": n["id"], "name": n["name"], "requires": n["requires"],
                        "mastery": m, "state": "已掌握" if m >= 0.7 else ("学习中" if m > 0.3 else "待学习")})
        return {"learner_id": learner_id, "path": out}

    def quiz(self, learner_id, node_id):
        node = NODE_MAP.get(node_id)
        if not node:
            return None
        mastery = self.store.get_mastery(learner_id, node_id)
        idx = min(len(node["items"]) - 1, int(mastery * len(node["items"])))
        item = node["items"][idx]
        return {"learner_id": learner_id, "node_id": node_id, "index": idx,
                "stem": item["stem"], "options": item["options"], "mastery": mastery}

    def _submit_answer(self, req):
        node = NODE_MAP.get(req["node_id"])
        if not node:
            return {"status": 404, "body": {"detail": "未知知识点"}}
        idx, ans = req["index"], req["answer"]
        if idx < 0 or idx >= len(node["items"]):
            return {"status": 422, "body": {"detail": "index 越界"}}
        item = node["items"][idx]
        correct = (ans == item["correct"])
        learner_id = req["learner_id"]
        before = self.store.get_mastery(learner_id, req["node_id"])
        # BKT：答对 p 提升，答错小幅下调（下限 0.05）
        after = min(0.98, before + 0.22 * (1 - before)) if correct else max(0.05, before - 0.06)
        self.store.set_mastery(learner_id, req["node_id"], after)
        ts = int(time.time() * 1000)
        event = {"learner_id": learner_id, "node_id": req["node_id"], "index": idx,
                 "answer": ans, "correct": correct, "ts": ts,
                 "mastery_before": before, "mastery_after": after,
                 "client_id": req.get("client_id")}
        self.store.append_event(event)                       # 每调用一次就计一次分
        self.store.set_fsrs(learner_id, req["node_id"],
                            {"due_ts": ts + (3 if correct else 1) * 86400000, "stability": round(after, 3)})
        if not correct:
            self.store.add_wrongbook({"learner_id": learner_id, "node_id": req["node_id"], "ts": ts})
        if after >= 0.7 and correct:
            self.store.add_card({"learner_id": learner_id, "node_id": req["node_id"], "ts": ts})
        n_events = len(self.store.events(learner_id, req["node_id"]))
        return {"status": 200, "body": {"ok": True, "correct": correct, "duplicate": False,
                                        "mastery_before": round(before, 4), "mastery_after": round(after, 4),
                                        "node_events": n_events, "event": event}}

    def submit_answer(self, req):
        """幂等入口：client_id 命中去重表 → 直接返回上次响应（duplicate: true），不再改掌握度。"""
        cid = req.get("client_id")
        with self._answer_lock:
            if cid:
                cached = self.store.get_dedup(cid)
                if cached is not None:
                    resp = dict(cached)
                    resp["duplicate"] = True
                    return {"status": 200, "body": resp}
            result = self._submit_answer(req)
            if cid and result["status"] == 200:
                self.store.set_dedup(cid, result["body"])
            return result

    def report(self, learner_id):
        ev = self.store.events(learner_id)
        by_node = {}
        for e in ev:
            by_node[e["node_id"]] = by_node.get(e["node_id"], 0) + 1
        return {"learner_id": learner_id, "total_events": len(ev), "node_events": by_node,
                "mastery": self.store.all_mastery(learner_id),
                "wrongbook": len([w for w in self.store.snapshot()["wrongbook"] if w["learner_id"] == learner_id]),
                "cards": len([c for c in self.store.snapshot()["cards"] if c["learner_id"] == learner_id]),
                "dedup_keys": len(self.store.snapshot()["answer_dedup"])}
