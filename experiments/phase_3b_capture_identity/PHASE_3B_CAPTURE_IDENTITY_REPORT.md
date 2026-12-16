# Phase 3B Capture and Session Identity Assessment

## 1. Executive summary

**Final verdict: leakage-safe evaluation for all six classes is not currently
possible to establish from these CSVs. Defer six-class evaluation until
independent capture/session evidence and additional flood groups are
available.**

All six original training CSVs contain the ten requested identity-related
columns. Their frame numbers are unique within each file and each sequence
starts at 1, but those numbers are file-local and repeat across files. TCP
stream identifiers also overlap numerically across files: 1,024 distinct
stream values occur in more than one CSV. Endpoint conversations and
non-empty MQTT client IDs do not overlap across files in this scan, but that
does not prove independent captures; the CSVs contain no explicit capture or
session identifier.

The strongest available session proxy is the bidirectional endpoint
conversation, which has the same observed group counts as `tcp.stream`.
However, `flood.csv` has only **one** stream/conversation, one non-empty
client ID, and one observed UTC hour/day bucket. A group-held-out six-class
evaluation cannot place flood examples in both training and testing without
splitting that sole candidate group. The files are also class-specific, so
holding out an entire source file removes that class from the other partition.

`test30_reduced.csv` is reported separately. It contains 99,290 rows and only
`mqtt.protoname` and `mqtt.ver` among the requested identity columns. It was
not counted as part of the six-class training data and no label/group
assignment was inferred for it.

## 2. CSV inventory

The six training sources and their class labels are from the saved model
manifest. Counts below were scanned from the available CSVs. The reduced
test file is deliberately separate.

| CSV | Class | Rows | Identity fields present |
|---|---|---:|---|
| `legitimate_1w.csv` | legitimate | 11,915,716 | All 10 requested fields |
| `malaria.csv` | dos | 130,223 | All 10 requested fields |
| `flood.csv` | flood | 613 | All 10 requested fields |
| `bruteforce.csv` | bruteforce | 14,501 | All 10 requested fields |
| `malformed.csv` | malformed | 10,924 | All 10 requested fields |
| `slowite.csv` | slowite | 9,202 | All 10 requested fields |
| `test30_reduced.csv` (separate) | not assigned | 99,290 | `mqtt.protoname`, `mqtt.ver` only |

Across each of the six training CSVs, the data has no blank values in
`frame.number`, `frame.time_epoch`, `tcp.stream`, `ip.src`, `ip.dst`,
`tcp.srcport` or `tcp.dstport`. Logical types observed are numeric for frame
number, epoch timestamp, stream number, ports and MQTT version; text for IP
addresses, client IDs and protocol names. CSV values were read as strings
for exact missing/distinct counting and then checked for numeric
convertibility. No non-empty values in these numeric identity columns failed
numeric conversion.

## 3. Identity-column analysis

### Per-file missing values and distinct counts

Each cell below is `missing / distinct non-empty`. The order in both
semicolon-delimited columns is explicit.

| CSV | Missing counts in order: frame.number; frame.time_epoch; tcp.stream; ip.src; ip.dst; tcp.srcport; tcp.dstport; mqtt.clientid; mqtt.protoname; mqtt.ver | Distinct counts in the same order |
|---|---|---|
| legitimate | 0; 0; 0; 0; 0; 0; 0; 11,915,706; 11,915,706; 11,915,706 | 11,915,716; 11,884,942; 10; 11; 11; 11; 11; 10; 1; 1 |
| dos (`malaria`) | 0; 0; 0; 0; 0; 0; 0; 130,208; 130,208; 130,208 | 130,223; 101,958; 15; 2; 2; 16; 16; 15; 1; 1 |
| flood | 0; 0; 0; 0; 0; 0; 0; 612; 612; 612 | 613; 612; 1; 2; 2; 2; 2; 1; 1; 1 |
| bruteforce | 0; 0; 0; 0; 0; 0; 0; 14,496; 13,071; 13,071 | 14,501; 14,304; 1,430; 2; 2; 1,431; 1,431; 1; 1; 1 |
| malformed | 0; 0; 0; 0; 0; 0; 0; 10,760; 10,104; 10,104 | 10,924; 9,964; 902; 2; 2; 903; 903; 4; 1; 1 |
| slowite | 0; 0; 0; 0; 0; 0; 0; 8,186; 8,186; 8,186 | 9,202; 9,202; 1,024; 2; 2; 1,025; 1,025; 1,016; 1; 1 |
| `test30_reduced.csv` | Not present; not present; not present; not present; not present; not present; not present; not present; 0; 0 | Not present; not present; not present; not present; not present; not present; not present; not present; 2; 2 |

“Not present” means the column is absent from the file, not that it has zero
missing rows. `test30_reduced.csv` therefore has no usable values for the
requested frame, stream, endpoint or client-ID analyses. Among its two
available requested columns, `mqtt.protoname` is text and `mqtt.ver` is
numeric; both have two distinct values and no blank rows.

### Frame, time, stream, endpoint and client-ID details

| CSV | Timestamp range (`frame.time_epoch`, Unix seconds) | Duplicate frame rows | Stream groups / repeated rows beyond first | Endpoint conversations | Non-empty client IDs / rows / repeats beyond first (maximum frequency) | UTC hour/day buckets |
|---|---|---:|---:|---:|---|---:|
| legitimate | 1,591,954,801.290201 – 1,592,559,903.447614 | 0 | 10 / 11,915,706 | 10 | 10 / 10 / 0 (1) | 169 / 8 |
| dos (`malaria`) | 1,591,799,819.003272 – 1,591,799,945.852774 | 0 | 15 / 130,208 | 15 | 15 / 15 / 0 (1) | 1 / 1 |
| flood | 1,591,954,552.210770 – 1,591,954,759.619093 | 0 | 1 / 612 | 1 | 1 / 1 / 0 (1) | 1 / 1 |
| bruteforce | 1,592,812,177.370831 – 1,592,814,414.793105 | 0 | 1,430 / 13,071 | 1,430 | 1 / 5 / 4 (5) | 2 / 1 |
| malformed | 1,593,619,876.359352 – 1,593,620,250.956929 | 0 | 902 / 10,022 | 902 | 4 / 164 / 160 (41) | 1 / 1 |
| slowite | 1,563,978,993.223513 – 1,563,978,993.920345 | 0 | 1,024 / 8,178 | 1,024 | 1,016 / 1,016 / 0 (1) | 1 / 1 |
| `test30_reduced.csv` | Not available | Not available | Not available | Not available | Not available | Not available |

Frame numbers are unique within each training CSV, with no within-file
duplicates detected. In each file their values span from 1 to that file's
row count. Thus the same numerical frame IDs occur across files and cannot
by themselves identify a capture or session.

Stream IDs recur across records by design when they identify a stream. The
“repeated rows beyond first” count is the number of non-empty stream rows
after the first row for each distinct ID; it is not an error/duplicate
packet count. The same interpretation applies to client-ID repetitions.
Client IDs are sparse: they are present on only a small fraction of rows in
most classes, so blank values cannot be assigned to a client/session from
these columns alone.

The endpoint-conversation count treats the four-tuple as a bidirectional
conversation by sorting the two `(IP, port)` endpoints. The corresponding
oriented endpoint tuple counts are twice those values in these sources
(20, 30, 2, 2,860, 1,804 and 2,048 respectively); a directed tuple separates
the two traffic directions.

### Cross-file identity reuse

- **TCP stream values:** 1,024 distinct numeric values occur in more than
  one training CSV. All 1,024 distinct stream IDs from `bruteforce.csv`,
  all 902 from `malformed.csv`, all 1,024 from `slowite.csv`, the one from
  `flood.csv`, the 15 from `malaria.csv`, and the 10 from `legitimate_1w.csv`
  are represented among those cross-file repeats. Therefore `tcp.stream`
  alone is not a globally unique group key; it is consistent with IDs being
  assigned locally during extraction.
- **Endpoint conversations:** no exact canonical endpoint tuple repeats
  across the six files in this scan.
- **Non-empty MQTT client IDs:** no exact non-empty client ID repeats across
  the six files in this scan.
- **Frame numbers:** numerical values overlap across files because each
  file's sequence begins at 1.

No cross-file endpoint/client overlap is evidence only about the observed
CSV values. It cannot prove separate capture provenance, separate devices,
or independent collection conditions; anonymization or per-file extraction
could also affect these identifiers.

## 4. Grouping-method comparison

| Method | What the CSVs establish | What they cannot establish | Leakage risks | Suitability |
|---|---|---|---|---|
| **A. Source-file grouping** | There are six source files, each assigned to exactly one class in the saved training manifest. This yields one source-file group for each class. | Whether each file corresponds to exactly one independent capture, whether files share packets/devices/sessions, or whether a file contains multiple capture segments. | A file-level split places a class's only source group entirely on one side. Training and testing cannot both contain all six classes. Treating separate files as independent captures is unverified. | **Not suitable** for a six-class train/test split. Use file identity as provenance metadata, not as proof of capture independence. |
| **B. TCP stream grouping** | All six files have numeric `tcp.stream`; the distinct stream counts are 10, 15, 1, 1,430, 902 and 1,024. Values are reused across files, so a safe key would at least need file context. | Whether stream identifiers are stable across captures, whether a stream equals a complete application session, whether several streams belong to one MQTT client/session, or whether same sessions occur in multiple files. | Splitting rows from a stream leaks packet/session behavior. Grouping by raw stream number globally can merge unrelated streams from separate files; grouping by `(file, stream)` still assumes file boundaries are meaningful. | **Best available proxy**, but insufficient for six-class group holdout because flood has one stream. May support exploratory grouped analysis for other classes only, not a validated six-class result. |
| **C. Endpoint grouping** | Canonical bidirectional endpoint conversation counts match stream counts in these CSVs. No canonical four-endpoint conversation repeats across files. | Whether endpoint tuples identify a device or capture across time, address translation, reused ports, or sessions; whether files were anonymized independently. | A directed four-tuple can split the two traffic directions. A canonical pair avoids that direction split but may still merge/reuse identities over time or miss same-device relations across changing addresses/ports. | **Useful corroborating proxy** when grouped with stream and time, but no additional flood groups are available and no capture independence is proven. |
| **D. MQTT client grouping** | Non-empty ID counts are 10, 15, 1, 1, 4 and 1,016 by class; IDs are very sparse and do not overlap across files. Most present IDs occur once. | Whether an ID uniquely identifies a physical device or session, whether IDs are stable, and the session membership of rows with blank client ID. | Same client may create multiple streams; IDs can be reused or changed. Most rows lack IDs, so packets may remain ungrouped or be assigned incorrectly. | **Not suitable as the sole split key.** Could be auxiliary metadata only after session membership and ID semantics are established. |
| **E. Time-based grouping** | `frame.time_epoch` is populated and numeric in all six sources. The table gives min/max and fixed UTC hour/day bucket counts. Legitimate spans 169 hour/8 day buckets; flood spans one hour/day bucket; each other class spans one or two hours and one day bucket. | Whether timestamps are synchronized across files, whether a time bucket corresponds to a capture/session, whether acquisition clocks share a reference, or whether there are gaps that represent separate sessions. | Nearby packets in one session can be split across adjacent blocks; class-specific capture dates can make time correlate with the label. Flood has only one observed hour/day, so coarse block holdout cannot place it on both sides. | **Not defensible as the primary split yet.** Could be a secondary temporal robustness test after group identity is known and class support is verified. |
| **5. Defer until better metadata** | The absence of explicit capture/session IDs and the single flood stream are directly observable limitations. | It does not answer future generalization until better provenance or additional data is obtained. | Avoids claiming independent generalization from a row/time split that may leak. | **Most defensible now.** Seek capture/session mapping and more independently collected flood groups before a six-class leakage-safe evaluation. |

## 5. Per-class candidate group support

These are observed candidate group counts, **not verified independent
capture/session counts**.

| Class | CSV row support | Source-file groups | `tcp.stream` groups | Canonical endpoint conversations | Distinct non-empty client IDs | UTC hour/day buckets |
|---|---:|---:|---:|---:|---:|---:|
| legitimate | 11,915,716 | 1 | 10 | 10 | 10 | 169 / 8 |
| dos | 130,223 | 1 | 15 | 15 | 15 | 1 / 1 |
| flood | 613 | 1 | **1** | **1** | **1** | **1 / 1** |
| bruteforce | 14,501 | 1 | 1,430 | 1,430 | 1 | 2 / 1 |
| malformed | 10,924 | 1 | 902 | 902 | 4 | 1 / 1 |
| slowite | 9,202 | 1 | 1,024 | 1,024 | 1,016 | 1 / 1 |

A group-aware split that holds out entire stream/conversation groups cannot
put flood in both training and testing because its only observed group would
have to be split or assigned wholly to one side. A source-file holdout has
only one group per class, so it also cannot preserve all six classes on both
sides. A row-wise or within-stream time split could retain flood labels in
both partitions, but would not be session-independent and risks leakage.
No split was performed for this assessment.

## 6. Leakage risks

1. **Class/source confounding:** each original CSV corresponds to one class
   under the saved label mapping. A source-file held-out test is therefore
   also a class-held-out test.
2. **Capture provenance unknown:** no field says which capture produced a
   row. CSV boundaries may be capture boundaries, but that is not established.
3. **Local stream numbering:** stream IDs overlap across files and frame IDs
   reset to 1; neither is a global identity without verified provenance.
4. **Within-session packet leakage:** randomly dividing packets from one TCP
   stream can put nearly identical connection/session behavior into both
   partitions.
5. **Endpoint and client incompleteness:** endpoints identify observed
   conversations, not devices over time; client IDs are absent from most
   records and do not establish row-to-session membership.
6. **Temporal confounding:** most attack files occupy a single UTC day and
   one/two hours; a time split may separate classes by acquisition period
   rather than test generalization. Flood has only one observed hour.
7. **Flood support:** 613 rows are concentrated in one stream/conversation.
   The effective independent group support is at most one under these
   observed proxies, irrespective of row count.

## 7. Recommended splitting strategy

1. **Do not claim leakage-safe six-class evaluation from the current CSVs.**
   Defer the primary evaluation.
2. Obtain original capture/session provenance or a dataset-level mapping
   that links source rows to capture, session, device/broker and campaign.
   If original PCAPs remain unavailable, seek the dataset source's capture
   metadata/documentation; do not infer capture identity from file names.
3. Obtain additional flood data from multiple independently identified
   streams/captures. A larger packet count from the same flood stream would
   not solve the independent-group limitation.
4. Once groups are verified, split by capture/session (and keep each stream
   and its derived timing context within one group). Fit all preprocessing
   from training groups only. Check that each class has enough independent
   groups before choosing the split.
5. If group metadata cannot be recovered, any file-aware or time-blocked
   fallback must be labeled exploratory and must report missing class
   support. It must not be presented as independent-capture validation.

Of the options reviewed, **deferring evaluation until better grouping
metadata and additional flood groups are available is the most defensible
choice**. Stream/conversation grouping is the best observed proxy, but it
cannot support all six classes in both partitions. Capture-aware grouping
would be preferred if evidence becomes available; it is not presently
verifiable.

## 8. Remaining uncertainties

- Whether each CSV is one capture, a concatenation of captures, a filtered
  portion of a capture, or a separately generated flow export.
- Whether the six CSVs share original capture sessions, devices, brokers,
  clients, attack campaigns or collection environments.
- Whether `tcp.stream` IDs were assigned independently per file and the
  correct parent session/device for each stream.
- Whether the endpoint values are original, anonymized or transformed, and
  whether network-address changes identify the same device.
- Why client IDs, protocol names and versions are populated only on limited
  rows, and whether a CONNECT-row ID can be joined to all packets in its
  MQTT session.
- Whether the reduced test file has a documented origin, labels, or
  independent capture groups. It is not included in the original six-class
  support calculations.
- Whether finer-than-hour time blocks could separate multiple flood
  subperiods; even if so, the single stream means such a split would not be
  stream-independent.
- Timestamp clock synchronization and acquisition/export timezone metadata.

## 9. Final verdict on leakage-safe evaluation

**NOT CURRENTLY POSSIBLE TO ESTABLISH A RELIABLE LEAKAGE-SAFE SPLIT FOR ALL
SIX CLASSES.**

The available fields support candidate stream, endpoint and temporal groups,
but do not verify independent capture/session identity. Source-file splitting
is confounded with class, stream/time grouping has only one flood group, and
client IDs are sparse. Do not perform or report a six-class group-held-out
evaluation until capture/session provenance is resolved and flood has
adequate independent group support.
