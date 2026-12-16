# Phase 3B Original MQTTset PCAP Investigation

## 1. Executive summary

The recovered directory contains all six expected original MQTTset PCAP
files. Five captures were read successfully with TShark 4.6.9 during this
investigation. Their total frame counts and unique TCP stream counts were
verified; MQTT-frame counts were counted both by the `mqtt` display filter
and by a non-empty `mqtt.msgtype` field, and the two methods agreed for each
file.

`capture_1w.pcap` is 1,093,676,216 bytes. An earlier full/non-streaming
TShark attempt encountered a memory allocation error. Per the instruction
not to rescan it, this investigation did not rerun TShark against that
capture. The previously reported streaming frame-count check completed with
**9,889,928 frames**. That is a previously reported result, not a result
reproduced in this run. Its TCP stream count and MQTT-frame count remain
unverified here.

For the five smaller captures, PCAP total-frame counts and stream counts
match the previously investigated corresponding CSV row and `tcp.stream`
counts exactly. Their MQTT-frame counts are lower than total frames because
the capture contains frames not identified by TShark's `mqtt` display
filter. For the legitimate capture, the PCAP streaming count is
**2,025,788 fewer** than the previously investigated
`legitimate_1w.csv` row count (11,915,716). The difference is unresolved;
without rescanning the large PCAP or validating historical export provenance,
the CSV cannot be asserted to be a one-row-per-frame export of this recovered
PCAP.

The recovered flood PCAP has **one TCP stream**, and `flood.csv` also has one
distinct stream ID. This confirms only one observed stream in the available
flood source, not independent flood sessions or captures. It does **not**
resolve the flood-class independent-group limitation. Do not claim that
independent capture/session validation is established.

## 2. PCAP inventory and results

File sizes were read from filesystem metadata. TShark results were collected
with Wireshark/TShark **4.6.9**. For the five smaller PCAPs, a TShark field
export was streamed and counted without retaining packet data in memory.
Unique TCP streams are the distinct non-empty `tcp.stream` field values
observed over all frames. MQTT frames are those selected by TShark's
`-Y mqtt` display filter; the count was cross-checked against frames with a
non-empty `mqtt.msgtype`.

| PCAP filename | Size (bytes) | TShark readability / evidence | Total frames | Unique TCP streams | MQTT frames |
|---|---:|---|---:|---:|---:|
| `bruteforce.pcapng` | 1,397,132 | Verified: exit code 0; no stderr | 14,501 | 1,430 | 2,921 |
| `capture_1w.pcap` | 1,093,676,216 | Full/non-streaming attempt reported memory allocation error. Previously reported streaming frame-count check completed; not rerun here. | 9,889,928* | Not verified in this investigation | Not verified |
| `capture_flood.pcap` | 8,212,656 | Verified: exit code 0; no stderr | 613 | 1 | 303 |
| `capture_malariaDoS.pcap` | 49,875,539 | Verified: exit code 0; no stderr | 130,223 | 15 | 93,317 |
| `malformed.pcap` | 1,038,590 | Verified: exit code 0; no stderr | 10,924 | 902 | 3,656 |
| `slowite.pcap` | 807,678 | Verified: exit code 0; no stderr | 9,202 | 1,024 | 2,032 |

\* Previously reported streaming result; it was not repeated because
rescanning the 1 GB capture was explicitly prohibited. The precise
memory-allocation diagnostic and the command/options of that failed attempt
were not preserved in the records available to this investigation.

### Readability interpretation

- For the five smaller files, TShark completed both the all-frame field
  stream and MQTT display-filter pass with exit code 0 and empty stderr.
- For `capture_1w.pcap`, the earlier allocation failure shows that the
  attempted full/non-streaming operation could not complete as configured.
  The subsequent successful streaming frame count indicates TShark could
  read and count frames through the streaming method. It does not verify
  stream cardinality, MQTT dissection counts, feature extraction parity or
  every field's decode quality.
- No PCAP bytes were changed. No TShark command was run against
  `capture_1w.pcap` in this investigation.

## 3. Comparison with previously investigated CSVs

CSV row and stream counts below come from the earlier read-only CSV identity
investigation. CSV rows are not assumed to be MQTT frames. Names are paired
by their corresponding class/source naming in the recovered dataset; this
pairing does not itself establish exact row-to-frame alignment.

| PCAP | Corresponding CSV | CSV rows | CSV distinct `tcp.stream` | PCAP total frames | PCAP TCP streams | Comparison |
|---|---|---:|---:|---:|---:|---|
| `bruteforce.pcapng` | `bruteforce.csv` | 14,501 | 1,430 | 14,501 | 1,430 | Frame and stream counts match |
| `capture_1w.pcap` | `legitimate_1w.csv` | 11,915,716 | 10 | 9,889,928* | Not verified | CSV has 2,025,788 more rows than the reported PCAP frame count; reason unknown |
| `capture_flood.pcap` | `flood.csv` | 613 | 1 | 613 | 1 | Frame and stream counts match |
| `capture_malariaDoS.pcap` | `malaria.csv` | 130,223 | 15 | 130,223 | 15 | Frame and stream counts match |
| `malformed.pcap` | `malformed.csv` | 10,924 | 902 | 10,924 | 902 | Frame and stream counts match |
| `slowite.pcap` | `slowite.csv` | 9,202 | 1,024 | 9,202 | 1,024 | Frame and stream counts match |

\* Previously reported streaming count, not rerun.

Exact matches for the five smaller captures are strong count-level
corroboration that those CSVs and PCAPs have compatible row populations.
They do not prove every feature value was exported identically or establish
which historical TShark version/options produced the CSVs. The legitimate
capture mismatch is material and remains unexplained. The CSV's own
`frame.number` values were previously observed to span 1 through 11,915,716;
they are not evidence that the recovered PCAP has that many frames.

## 4. Why total frames and MQTT frames differ

“Total frames” counts every captured packet/frame in the file, including
non-MQTT traffic and transport-level packets such as TCP setup, acknowledgments
and connection teardown. “MQTT frames” here means frames selected by the
TShark display filter `mqtt`; these are the frames TShark identifies as
containing the MQTT dissector protocol. A TCP stream can therefore contain
many total frames but only some MQTT frames.

For the five verified small captures, the `-Y mqtt` count matched the count
of frames with a non-empty `mqtt.msgtype`, which supports this operational
definition for those files. That agreement does not prove that every
malformed or unsupported MQTT frame is recognized by the dissector. No MQTT
frame count was measured for `capture_1w.pcap`.

The dataset CSV exports were previously found to have row counts equal to
total frames for the five smaller corresponding captures, not to the MQTT
counts in the table. This is consistent with all-frame feature export, but
the exact historical export settings were not established by this count
comparison alone.

## 5. Capture and stream interpretation

The flood PCAP's 613 total frames contain one distinct `tcp.stream` and 303
TShark-identified MQTT frames. The matching CSV contains 613 rows and one
stream ID. Thus the recovered PCAP confirms one stream in the available
flood capture; it does not reveal multiple independent flood sessions.

One PCAP file is not automatically one independent experimental group, and
one stream is not automatically one complete session or attack campaign.
The available counts cannot establish whether the flood capture contains
other traffic contexts not represented as TCP streams, whether related
captures exist elsewhere, or whether the source CSV/PCAP derive from
independent collection sessions. No capture/session-aware train/test split
was performed.

## 6. Verified results, reported results, and unknowns

### Verified during this investigation

- Six named files exist in
  `recovery/mqqset_original/Data/PCAP`; their byte sizes are listed above.
- TShark 4.6.9 completed all-frame and MQTT-filtered streaming counts for
  the five PCAPs other than `capture_1w.pcap`, each with exit code 0 and no
  stderr.
- Total frames, distinct `tcp.stream` values and MQTT-filter counts for
  those five files are listed above. For each, the MQTT filter and
  `mqtt.msgtype` methods agreed.
- The five smaller PCAP total-frame and stream counts match the earlier CSV
  row and stream counts.
- The reported flood PCAP has a single TCP stream; the corresponding CSV
  also has one stream.

### Previously reported, not rerun

- A full/non-streaming attempt on `capture_1w.pcap` encountered a memory
  allocation error.
- A successful streaming frame-count check of that capture reported
  9,889,928 frames.
- These results were supplied as prior run results for this task. To honor
  the no-rescan restriction, they were not independently reproduced here.

### Not established

- The exact allocation error text, failed command and options.
- Unique TCP stream count or MQTT frame count for `capture_1w.pcap`.
- Why `legitimate_1w.csv` has 2,025,788 more rows than the previously
  reported `capture_1w.pcap` frame count.
- Exact CSV-to-PCAP row alignment, feature-value equivalence, or the
  historical TShark version, filters, decode-as and export options.
- Whether each PCAP corresponds to an independent capture/session, whether
  multiple files share devices or campaigns, or whether additional
  independent flood captures exist.
- Whether TShark's MQTT dissection identifies every malformed or
  unsupported MQTT frame in these captures.

## 7. Final verdict on the flood independent-group limitation

**The recovered PCAPs do not resolve the flood-class independent-group
limitation.** The verified flood file contains only one TCP stream, matching
the one stream observed in `flood.csv`. This is evidence for one observed
stream, not evidence for multiple independent flood groups. The other five
captures add no independently labeled flood session.

## 8. Readiness recommendation for the next Phase 3B step

Keep the baseline and source data unchanged. The next step should be a
provenance and alignment investigation, not training: determine why the
legitimate CSV and recovered PCAP counts differ, recover any dataset
capture/session metadata and historical extraction configuration, and seek
additional independently identified flood captures/streams. Until group
identity and adequate flood group support are established, do not claim
capture/session-independent six-class evaluation.
