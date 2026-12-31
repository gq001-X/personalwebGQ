"""酒店核对与交接的纯规则。只返回建议，不在这里提交或接手任务。"""
import math
import time

from app.core import CONFIG


# 编号、发现的事实和下一步分开，供核对结果和客房待办共同使用。
ISSUES = {
    "CLEANING": ("清扫尚未确认完成", "核实并补录清扫完成时间"),
    "INSPECTION": ("查房未通过或记录缺失，请客房人员核实", "请客房人员查房并登记结果"),
    "REPAIR": ("维修复查尚未完成或依据缺失", "核对维修单，补齐复查结果或无需复查的依据"),
    "INVALID_TIME": ("快照时间缺失或异常，请核实采集时间", "校正采集时间并重新核对房态"),
    "EXPIRED": ("快照已过期，暂未更新，不能作为当前房态承诺", "获取现场最新记录并重新核对房态"),
}


def assess_room(case, *, now=None):
    """将房态与核对时点转换为可追溯的风险清单。恰好 12 小时仍在有效期内。"""
    now = time.time() if now is None else now
    codes = []
    if case.get("cleaning") != "DONE":
        codes.append("CLEANING")
    if case.get("inspection") != "PASSED":
        codes.append("INSPECTION")
    if case.get("repair") not in ("PASSED", "NOT_APPLICABLE"):
        codes.append("REPAIR")
    updated = case.get("updated")
    if (type(updated) not in (int, float) or not 0 < updated <= now
            or not math.isfinite(updated)):
        codes.append("INVALID_TIME")
    elif now - updated > CONFIG["app"]["snapshot_hours"] * 3600:
        codes.append("EXPIRED")
    return {
        "status": "NEEDS_REVIEW" if codes else "RECORDS_COMPLETE",
        "needs_human": True,
        "codes": codes,
        "reasons": [ISSUES[code][0] for code in codes],
    }


def build_handoff(case, assessment):
    """按同一轮核对生成交接清单。记录齐全时，保留人工决定。"""
    codes = assessment["codes"]
    return {
        "room": case["room"],
        "version": case["version"],
        "tasks": [ISSUES[code][1] for code in codes] or ["复核现场状态，交授权人员决定是否交付"],
        "notice": "确认接手只表示接收待办，入住仍由授权人员决定。",
    }


def review_is_current(case, result, versions, *, now=None):
    """核对时、分派前和接手前共用。时间推移也可能使旧结论失效。"""
    if (case["id"] != result["case_id"] or case["version"] != result["case_version"]
            or case["updated"] != result["as_of"]):
        return False
    if any(versions.get(r["id"]) != r["version"] for r in result["evidence"]):
        return False
    current = assess_room(case, now=now)
    # 早期保存的核对单只有 reasons，没有 codes。
    return (current["reasons"] == result["reasons"]
            and current["codes"] == result.get("codes", current["codes"]))
