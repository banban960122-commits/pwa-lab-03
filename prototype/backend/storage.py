"""极简持久化层：JSON 文件 + 线程锁，模拟 events / answer_dedup / mastery 等表。"""
import json
import os
import threading

DB_PATH = os.environ.get("QISI_DB", os.path.join(os.path.dirname(__file__), "lab3_results", "state.json"))


class Storage:
    def __init__(self):
        self._lock = threading.RLock()
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        if os.path.exists(DB_PATH):
            with open(DB_PATH, encoding="utf-8") as f:
                self.data = json.load(f)
        else:
            self.data = {"events": [], "answer_dedup": {}, "mastery": {},
                         "fsrs": {}, "wrongbook": [], "cards": []}
            self._save()

    def _save(self):
        tmp = DB_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, DB_PATH)

    def snapshot(self):
        with self._lock:
            return json.loads(json.dumps(self.data, ensure_ascii=False))

    def events(self, learner_id=None, node_id=None):
        with self._lock:
            return [e for e in self.data["events"]
                    if (learner_id is None or e["learner_id"] == learner_id)
                    and (node_id is None or e["node_id"] == node_id)]

    def append_event(self, event):
        with self._lock:
            self.data["events"].append(event)
            self._save()

    def get_dedup(self, client_id):
        with self._lock:
            return self.data["answer_dedup"].get(client_id)

    def set_dedup(self, client_id, response):
        with self._lock:
            self.data["answer_dedup"][client_id] = response
            self._save()

    def get_mastery(self, learner_id, node_id):
        with self._lock:
            return self.data["mastery"].get(f"{learner_id}:{node_id}", 0.30)

    def set_mastery(self, learner_id, node_id, value):
        with self._lock:
            self.data["mastery"][f"{learner_id}:{node_id}"] = round(value, 4)
            self._save()

    def all_mastery(self, learner_id):
        with self._lock:
            pre = f"{learner_id}:"
            return {k[len(pre):]: v for k, v in self.data["mastery"].items() if k.startswith(pre)}

    def add_wrongbook(self, rec):
        with self._lock:
            self.data["wrongbook"].append(rec)
            self._save()

    def add_card(self, rec):
        with self._lock:
            self.data["cards"].append(rec)
            self._save()

    def set_fsrs(self, learner_id, node_id, rec):
        with self._lock:
            self.data["fsrs"][f"{learner_id}:{node_id}"] = rec
            self._save()

    def clear(self):
        with self._lock:
            self.data = {"events": [], "answer_dedup": {}, "mastery": {},
                         "fsrs": {}, "wrongbook": [], "cards": []}
            self._save()
