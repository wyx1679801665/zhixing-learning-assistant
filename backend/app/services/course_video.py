"""Video sources are never fetched server-side. Only a fixed player may be framed."""

import json
import re
from datetime import date
from typing import Literal
from urllib.parse import urlsplit, parse_qs

from pydantic import BaseModel, Field, ConfigDict
from app.core.db import dump, insert, one, rows, run, uid, now
from app.core.security import fail


class Video(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    source_type: Literal["local", "bilibili", "direct", "external"]
    title: str = Field(min_length=1, max_length=200)
    source_license: str = Field(min_length=1, max_length=1000)
    source_url: str = Field(default="", max_length=2048)
    version_id: str = ""
    caption_id: str = ""
    description: str = Field(default="", max_length=500)
    cover_url: str = Field(default="", max_length=2048)
    duration_seconds: int = Field(default=0, ge=0, le=604800)
    required: bool = False


def https(url):
    try:
        u = urlsplit(url)
        if (
            u.scheme == "https"
            and u.hostname
            and not u.username
            and not u.password
            and u.port in (None, 443)
            and "\\" not in url
            and not re.search(r"\s", url)
            and re.fullmatch(r"[a-z0-9.-]+\.[a-z]{2,}", u.hostname)
        ):
            return u
    except ValueError:
        pass
    fail(422, "请使用有效的 HTTPS 域名地址")


def preview(v):
    data = v.model_dump()
    if v.cover_url:
        https(v.cover_url)
    if v.source_type == "local":
        if not v.version_id or v.source_url:
            fail(422, "本地视频须绑定资料版本")
        return data
    if v.version_id:
        fail(422, "外部视频不能绑定本地版本")
    u = https(v.source_url)
    if v.source_type == "bilibili":
        match = re.fullmatch(r"/video/(BV[A-Za-z0-9]{10})/?", u.path)
        p = parse_qs(u.query).get("p", ["1"])[0]
        if (
            u.hostname not in ("www.bilibili.com", "bilibili.com", "m.bilibili.com")
            or not match
            or not re.fullmatch("[1-9][0-9]{0,3}", p)
        ):
            fail(422, "请输入 B 站 BV 视频页地址，分集可带 ?p=序号")
        bv = match[1]
        data.update(
            source_url=f"https://www.bilibili.com/video/{bv}/?p={p}",
            embed_url=f"https://player.bilibili.com/player.html?bvid={bv}&page={p}&autoplay=0",
        )
    return data


def validate(lesson, local, captions):
    known = set()
    for v in lesson.videos:
        d = preview(v)
        if v.caption_id and (
            v.caption_id not in captions or v.source_type not in ("local", "direct")
        ):
            fail(422, "请关联本课时的 WebVTT 字幕文件")
        if v.source_type == "local" and v.version_id not in local:
            fail(422, "本地视频未关联或不可用")
        key = v.version_id or d["source_url"]
        if key in known:
            fail(422, "请勿重复添加同一视频")
        known.add(key)
    for vid, title in local.items():
        if vid not in known:
            lesson.videos.append(
                Video(
                    source_type="local",
                    title=title,
                    version_id=vid,
                    source_license="见资料库来源及许可",
                )
            )
    if len(lesson.videos) > 20:
        fail(422, "每课时最多 20 个视频")


def store(db, lid, videos):
    for i, v in enumerate(videos):
        insert(
            db,
            "offering_lesson_videos",
            id=uid(),
            lesson_id=lid,
            position=i,
            config=dump(v.model_dump()),
        )


def progress(db, vid, s):
    p = one(
        db, "SELECT * FROM offering_video_progress WHERE video_id=:v AND student_id=:s", v=vid, s=s
    )
    if not p:
        return dict(revision=0, position_seconds=0, watched_seconds=0, started=False)
    p.pop("student_id")
    p.pop("watched_ranges")
    return p


def items(db, lid, s=None):
    result = []
    for row in rows(
        db, "SELECT * FROM offering_lesson_videos WHERE lesson_id=:l ORDER BY position", l=lid
    ):
        v = preview(Video.model_validate_json(row["config"]))
        v["id"] = row["id"]
        if s:
            v["progress"] = progress(db, row["id"], s)
        result.append(v)
    return result


class Checkpoint(BaseModel):
    model_config = ConfigDict(allow_inf_nan=False)
    revision: int = Field(ge=0)
    action: Literal["play", "visit", "finish", "plan"]
    planned_date: date | None = None
    position_seconds: float = Field(default=0, ge=0, le=604800)
    duration_seconds: float = Field(default=0, ge=0, le=604800)
    ranges: list[tuple[float, float]] = Field(default_factory=list, max_length=100)


def checkpoint(db, vid, s, config, body):
    old = (
        one(
            db,
            "SELECT * FROM offering_video_progress WHERE video_id=:v AND student_id=:s",
            v=vid,
            s=s,
        )
        or {}
    )
    if old.get("revision", 0) != body.revision:
        fail(409, "视频进度已变化，请刷新后继续")
    planned = old.get("planned_date")
    pos = old.get("position_seconds", 0)
    spans = json.loads(old.get("watched_ranges", "[]"))
    done = old.get("completion_type")
    started = old.get("started", 0)
    if body.action == "plan":
        planned = body.planned_date.isoformat() if body.planned_date else None
    elif body.action == "play":
        if config["source_type"] not in ("direct", "local"):
            fail(422, "外站无法获取真实播放数据")
        pos = body.position_seconds
        started = 1
        merged = []
        for a, b in sorted(spans + list(map(list, body.ranges))):
            if not 0 <= a < b <= 604800:
                fail(422, "无效观看区间")
            if merged and a <= merged[-1][1] + 0.05:
                merged[-1][1] = max(merged[-1][1], b)
            else:
                merged.append([a, b])
        spans = merged[:1000]
        length = body.duration_seconds
        if length and sum(max(0, min(b, length) - a) for a, b in spans) >= length * 0.9:
            done = "coverage"
    elif body.action == "visit":
        if config["source_type"] in ("direct", "local"):
            fail(422, "请先播放")
        started = 1
    elif not started:
        fail(409, "请先打开视频")
    else:
        done = done or "manual"
    run(
        db,
        """INSERT INTO offering_video_progress VALUES(:v,:s,:p,:r,:w,:d,:plan,:started,:rev,:t)
        ON CONFLICT(video_id,student_id) DO UPDATE SET position_seconds=:p,watched_ranges=:r,
        watched_seconds=:w,completion_type=:d,planned_date=:plan,started=:started,revision=:rev,updated_at=:t""",
        v=vid,
        s=s,
        p=pos,
        r=dump(spans),
        w=sum(b - a for a, b in spans),
        d=done,
        plan=planned,
        started=started,
        rev=body.revision + 1,
        t=now(),
    )
    return progress(db, vid, s)


def stats(db, args, roster):
    return rows(
        db,
        """WITH roster AS ("""
        + roster
        + """)
      SELECT l.title lesson,json_extract(v.config,'$.title') title,
      json_extract(v.config,'$.source_type') source_type,
      json_extract(v.config,'$.duration_seconds') duration_seconds,
      sum(coalesce(p.started,0)) started,count(p.completion_type) completed,
      sum(case when p.completion_type='manual' then 1 else 0 end) manual,
      coalesce(sum(p.watched_seconds),0) seconds FROM offering_lesson_videos v
      JOIN offering_lessons l ON v.lesson_id=l.id JOIN offering_chapters c ON c.id=l.chapter_id
      LEFT JOIN offering_video_progress p ON p.video_id=v.id AND p.student_id IN (SELECT id FROM roster)
      WHERE c.offering_id=:o GROUP BY v.id ORDER BY c.position,l.position,v.position""",
        **args,
    )
