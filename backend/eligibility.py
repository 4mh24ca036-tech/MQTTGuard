"""Decide whether a feature row carries enough evidence for an MQTT-specific result.

The rules use only fields the saved model already consumes and were derived from
measurements on the six original class CSVs (see
``experiments/submission/PREDICTION_MISMATCH_INVESTIGATION.md``):

* ``tcp.len == 0`` never co-occurs with a decoded MQTT field (0 rows across
  ``bruteforce``, ``flood``, ``malaria``, ``slowite`` and ``malformed``).
* ``mqtt.msgtype`` is present exactly when tshark decoded an MQTT PDU, and the
  saved vocabulary never contains message type ``0``.
* ``slowite.csv`` is the only class file that contains TCP payload without a
  decoded MQTT layer (1,024 rows).

The model is never altered here: eligibility is reported next to the prediction so
the dashboard cannot present a TCP-level guess as a confirmed MQTT classification.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Mapping

# The MQTT fields of the saved 33-feature schema.
MQTT_FEATURES: tuple[str, ...] = (
    "mqtt.conack.flags",
    "mqtt.conack.flags.reserved",
    "mqtt.conack.flags.sp",
    "mqtt.conack.val",
    "mqtt.conflag.cleansess",
    "mqtt.conflag.passwd",
    "mqtt.conflag.qos",
    "mqtt.conflag.reserved",
    "mqtt.conflag.retain",
    "mqtt.conflag.uname",
    "mqtt.conflag.willflag",
    "mqtt.conflags",
    "mqtt.dupflag",
    "mqtt.hdrflags",
    "mqtt.kalive",
    "mqtt.len",
    "mqtt.msg",
    "mqtt.msgid",
    "mqtt.msgtype",
    "mqtt.proto_len",
    "mqtt.protoname",
    "mqtt.qos",
    "mqtt.retain",
    "mqtt.sub.qos",
    "mqtt.suback.qos",
    "mqtt.ver",
    "mqtt.willmsg",
    "mqtt.willmsg_len",
    "mqtt.willtopic",
    "mqtt.willtopic_len",
)

MQTT = "mqtt"
NO_PAYLOAD = "no_payload"
PAYLOAD_WITHOUT_MQTT = "payload_without_mqtt"
INVALID_MQTT = "invalid_mqtt"
UNDETERMINED = "undetermined"

#: Every status, in reporting order.
STATUSES: tuple[str, ...] = (MQTT, NO_PAYLOAD, PAYLOAD_WITHOUT_MQTT, INVALID_MQTT, UNDETERMINED)

#: Statuses that must not be presented as an MQTT attack classification.
NOT_ELIGIBLE_STATUSES = frozenset({NO_PAYLOAD, PAYLOAD_WITHOUT_MQTT, INVALID_MQTT})

LABELS: dict[str, str] = {
    MQTT: "MQTT message present",
    NO_PAYLOAD: "No TCP payload",
    PAYLOAD_WITHOUT_MQTT: "Payload without decoded MQTT",
    INVALID_MQTT: "Inconsistent MQTT evidence",
    UNDETERMINED: "MQTT eligibility unknown",
}

DETAILS: dict[str, str] = {
    MQTT: "The row contains a decoded MQTT message, so the model output is an MQTT-specific classification.",
    NO_PAYLOAD: (
        "tcp.len is 0: the segment carries no data, so it cannot contain an MQTT message. "
        "The model still returns a class, but it is a TCP-level guess, not an MQTT attack classification."
    ),
    PAYLOAD_WITHOUT_MQTT: (
        "The segment carries TCP data but no MQTT field was decoded, so MQTT traffic could not be "
        "confirmed for this record."
    ),
    INVALID_MQTT: (
        "tcp.len is 0, yet MQTT fields are present. Such a row cannot be a complete MQTT message, "
        "so no MQTT-specific result is reported."
    ),
    UNDETERMINED: (
        "MQTT eligibility cannot be determined for this row, so the model output is reported without "
        "an MQTT-specific interpretation."
    ),
}


@dataclass(frozen=True)
class Eligibility:
    """The verdict for one row plus the evidence it was based on."""

    status: str
    eligible: bool
    label: str
    detail: str
    evidence: dict[str, Any] = field(default_factory=dict)


def describe(status: str) -> tuple[str, str]:
    """Return the user-facing label and explanation recorded for a status."""
    return LABELS.get(status, LABELS[UNDETERMINED]), DETAILS.get(status, DETAILS[UNDETERMINED])


def is_signal(value: Any) -> bool:
    """True when a field holds an observed, non-empty, non-zero value.

    The saved vocabularies encode 'field absent' as the number ``0`` and the CSV
    files leave the cell empty, so both spellings mean "no observation" here.
    """
    if value is None:
        return False
    if isinstance(value, bool):  # bool is an int subclass; keep it explicit
        return True
    if isinstance(value, (int, float)):
        return value == value and value != 0  # NaN-safe
    text = str(value).strip()
    if text == "":
        return False
    try:
        return float(text) != 0
    except ValueError:
        return True


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return None if value != value else float(value)
    try:
        return float(str(value).strip())
    except (TypeError, ValueError):
        return None


def assess(feature_values: Mapping[str, Any]) -> Eligibility:
    """Classify one feature row as MQTT-bearing, payload-only, empty or unknown."""
    if "tcp.len" not in feature_values:
        label, detail = describe(UNDETERMINED)
        return Eligibility(
            status=UNDETERMINED,
            eligible=True,
            label=label,
            detail="This model does not expose tcp.len, so MQTT eligibility is unknown.",
            evidence={"tcp_len": None, "mqtt_signals": []},
        )

    tcp_len = _number(feature_values.get("tcp.len"))
    signals = [name for name in MQTT_FEATURES if is_signal(feature_values.get(name))]
    evidence = {
        "tcp_len": tcp_len,
        "mqtt_signals": signals,
        "msgtype": feature_values.get("mqtt.msgtype"),
    }

    if tcp_len is None:
        status = UNDETERMINED
    elif tcp_len == 0:
        status = INVALID_MQTT if signals else NO_PAYLOAD
    elif not signals:
        status = PAYLOAD_WITHOUT_MQTT
    else:
        status = MQTT

    label, detail = describe(status)
    if status == MQTT:
        msgtype = _number(feature_values.get("mqtt.msgtype"))
        if msgtype is not None:
            detail = (
                f"The row contains a decoded MQTT message (type {int(msgtype)}). "
                "The model output is an MQTT-specific classification."
            )
    return Eligibility(
        status=status,
        eligible=status not in NOT_ELIGIBLE_STATUSES,
        label=label,
        detail=detail,
        evidence=evidence,
    )


def assess_frame(frame: Any) -> list[Eligibility]:
    """Vectorised eligibility for a whole chunk, using the same rules as assess().

    ``frame`` must already be restricted to the model features and use the values
    that will be sent to the pipeline, so batch and single-row results agree.
    """
    import numpy as np
    import pandas as pd

    if "tcp.len" not in frame.columns:
        return [assess({}) for _ in range(len(frame))]

    tcp_len = pd.to_numeric(frame["tcp.len"], errors="coerce")
    mqtt_columns = [name for name in MQTT_FEATURES if name in frame.columns]
    any_signal = pd.Series(False, index=frame.index)
    signal_count = pd.Series(0, index=frame.index)
    for name in mqtt_columns:
        series = frame[name]
        text = series.astype(str).str.strip()
        numeric = pd.to_numeric(series, errors="coerce")
        # Non-numeric text (for example "MQTT" or a hex payload) is a real signal.
        signal = series.notna() & text.ne("") & numeric.fillna(1).ne(0)
        any_signal = any_signal | signal
        signal_count = signal_count + signal.astype(int)

    zero_payload = tcp_len.eq(0)
    positive_payload = tcp_len.gt(0)
    status = np.select(
        [
            tcp_len.isna(),
            zero_payload & any_signal,
            zero_payload & ~any_signal,
            positive_payload & ~any_signal,
            positive_payload & any_signal,
        ],
        [UNDETERMINED, INVALID_MQTT, NO_PAYLOAD, PAYLOAD_WITHOUT_MQTT, MQTT],
        default=UNDETERMINED,
    )

    results: list[Eligibility] = []
    for position, value in enumerate(status):
        state = str(value)
        label, detail = describe(state)
        length = tcp_len.iloc[position]
        results.append(
            Eligibility(
                status=state,
                eligible=state not in NOT_ELIGIBLE_STATUSES,
                label=label,
                detail=detail,
                evidence={
                    "tcp_len": None if length != length else float(length),
                    "mqtt_signals": int(signal_count.iloc[position]),
                },
            )
        )
    return results
