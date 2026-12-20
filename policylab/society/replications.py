"""Local background series. A committed checkpoint is always a whole matched population."""
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import re
import threading
import time
from uuid import uuid4

from .series import design, fingerprint, replicate, validate
from .service import SAVED
from .settings import model_id


class Paused(Exception):
    pass


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def commit(path,data):
    pending=path.with_suffix("."+uuid4().hex+".tmp")
    with pending.open("x",encoding="utf-8") as file:
        json.dump(data,file,ensure_ascii=False,allow_nan=False,separators=(",",":"))
        file.flush()
        os.fsync(file.fileno())
    pending.replace(path)


@dataclass
class Work:
    key:str
    spec:dict
    done:int
    seconds:float
    status:str="running"
    seed:int|None=None
    fraction:float=0
    error:str=""
    stop:threading.Event=field(default_factory=threading.Event)

    def report(self):
        count=self.spec["count"]
        left=count-self.done-self.fraction
        eta=round(self.seconds*left/self.done) if self.done else None
        return dict(id=self.key,status=self.status,count=count,done=self.done,seed=self.seed,
                    progress=round(100*(self.done+self.fraction)/count,2),error=self.error,
                    seconds=round(self.seconds,2),eta=eta)


class Series:
    """Independent of the active simulation lock. Keep one CPU-intensive job at a time."""
    def __init__(self,root=SAVED.parent/"series",run=replicate):
        self.root=Path(root)
        self.lock=threading.RLock()
        self.current=None
        self.run=run
        self.model=model_id()

    def folder(self,key):
        if not isinstance(key,str) or not re.fullmatch("[0-9a-f]{64}",key):
            raise ValueError("Неверный номер серии.")
        path=self.root/key
        if path.resolve().parent!=self.root.resolve():
            raise ValueError("Неверный путь серии.")
        return path

    def load(self,key):
        path=self.folder(key)/"spec.json"
        if not path.is_file():
            raise ValueError("Серия не найдена.")
        spec=read(path)
        if fingerprint(spec)!=key or spec.get("model")!=self.model:
            raise ValueError("Параметры серии или модель изменились.")
        return spec

    def checkpoints(self,key,spec):
        folder=self.folder(key)
        for i in range(spec["count"]):
            seed=spec["config"]["seed"]+i
            path=folder/f"{seed}.json"
            if not path.is_file():
                break
            block=read(path)
            if (block.get("id")!=key or block.get("result",{}).get("seed")!=seed
                    or block.get("digest")!=fingerprint(block["result"])):
                raise ValueError(f"Повреждён результат с начальным числом {seed}.")
            yield block

    def restore(self,key,spec):
        seconds=0
        count=0
        for block in self.checkpoints(key,spec):
            seconds+=block["seconds"]
            count+=1
        return Work(key,spec,count,seconds,status="complete" if count==spec["count"] else "paused")

    def start(self,spec):
        spec=validate(spec)
        if spec["model"]!=self.model:
            raise ValueError("Модель изменилась. Перезапустите приложение.")
        key=fingerprint(spec)
        with self.lock:
            if self.current and self.current.status in ("running","pausing"):
                if self.current.key==key:
                    return self.current.report()
                raise ValueError("Дождитесь окончания серии или приостановите её.")
            path=self.folder(key)
            path.mkdir(parents=True,exist_ok=True)
            if not (path/"spec.json").exists():
                commit(path/"spec.json",spec)
            job=self.restore(key,self.load(key))
            self.current=job
            if job.status!="complete":
                job.status="running"
                threading.Thread(target=self.worker,args=(job,),daemon=True,name="policy-series").start()
            return job.report()

    def worker(self,job):
        def progress(step,total):
            if job.stop.is_set():
                raise Paused
            with self.lock:
                job.fraction=step/total
        try:
            while job.done<job.spec["count"]:
                if job.stop.is_set():
                    raise Paused
                seed=job.spec["config"]["seed"]+job.done
                with self.lock:
                    job.seed=seed
                started=time.monotonic()
                row=self.run(job.spec,seed,progress)
                if job.stop.is_set():
                    raise Paused
                if model_id()!=self.model:
                    raise ValueError("Исходники изменились. Перезапустите приложение для новой серии.")
                elapsed=time.monotonic()-started
                commit(self.folder(job.key)/f"{seed}.json",
                       dict(result=row,digest=fingerprint(row),id=job.key,seconds=elapsed))
                with self.lock:
                    job.done+=1
                    job.fraction=0
                    job.seconds+=elapsed
            state="complete"
        except Paused:
            state="paused"
        except Exception as exc:
            state="failed"
            job.error=str(exc)[:400] or type(exc).__name__
        with self.lock:
            job.status=state
            job.seed=None
            job.fraction=0

    def status(self,key):
        with self.lock:
            if self.current and self.current.key==key:
                return self.current.report()
        spec=self.load(key)
        return self.restore(key,spec).report()

    def catalog(self):
        entries=[]
        paths=sorted(self.root.glob("*/spec.json"),key=lambda path:path.stat().st_mtime,reverse=True)
        for path in paths:
            key=path.parent.name
            try:
                spec=self.load(key)
            except (ValueError,OSError):
                continue
            entries.append(dict(id=key,count=spec["count"],size=spec["config"]["households"],
                                seed=spec["config"]["seed"],mode=spec["mode"],years=spec["years"],
                                title=spec["plans"][0]["draft"].get("text") or
                                      " + ".join(c["key"] for c in spec["plans"][0]["draft"]["law"]["clauses"])))
        with self.lock:
            current=self.current.report() if self.current else None
        return dict(entries=entries,current=current)

    def request(self,payload,origin=None):
        if not isinstance(payload,dict):
            raise ValueError("Укажите действие с серией.")
        action=payload.get("action")
        key=payload.get("id")
        if action=="list":
            return self.catalog()
        if action=="start" and origin is not None:
            return self.start(design(origin,payload.get("options")))
        if action=="import":
            return self.start(payload.get("spec"))
        if action=="status":
            return self.status(key)
        if action=="pause":
            with self.lock:
                if self.current and self.current.key==key and self.current.status=="running":
                    self.current.stop.set()
                    self.current.status="pausing"
            return self.status(key)
        spec=self.load(key)
        if action=="resume":
            return self.start(spec)
        if action=="result":
            rows=[block["result"] for block in self.checkpoints(key,spec)]
            return dict(id=key,spec=spec,rows=rows)
        if action=="detail":
            seed=payload.get("seed")
            if type(seed) is not int or not spec["config"]["seed"]<=seed<spec["config"]["seed"]+self.status(key)["done"]:
                raise ValueError("Этот повтор ещё не завершён.")
            if model_id()!=self.model:
                raise ValueError("Версия изменилась. Перезапустите приложение.")
            pair=payload.get("pair")
            if not isinstance(pair,str):
                raise ValueError("Укажите пару.")
            return self.run(spec,seed,detail=pair,focus=payload.get("focus"))
        raise ValueError("Неизвестное действие с серией.")
