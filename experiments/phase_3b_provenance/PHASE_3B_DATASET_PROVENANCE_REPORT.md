# Phase 3B Recovered MQTTset Dataset Provenance Report

## Executive summary

The recovered package provides source PCAP and CSV files, a dataset README,
three Python scripts and a requirements file. The README says the CSV
features were extracted from PCAPs with TShark and identifies IoT-Flock and
MQTTSA as tools used in the dataset work. However, the recovered package
does not contain a script or command showing how a PCAP was converted to a
CSV, a TShark version/configuration, a packet filter, a field-export
configuration, a capture/session manifest, or a flood-generation command.

The legitimate discrepancy remains unresolved. The available
`legitimate_1w.csv` has 11,915,716 rows, while a previously completed
streaming frame-count check for `capture_1w.pcap` reported 9,889,928 frames,
a difference of 2,025,788 rows. The large PCAP was not rescanned. The
recovered scripts consume and transform CSVs; they do not establish the
origin of this count difference.

Only one flood-named raw capture (`capture_flood.pcap`) and one flood-named
source CSV (`flood.csv`) are present. Previously verified counts for this
pair are 613 PCAP frames, 613 CSV rows and one TCP stream. The package's
augmentation script repeats rows from the existing flood CSV to build an
augmented dataset; this does not create independent flood captures or
sessions. The recovered evidence therefore does not resolve the flood
independent-group limitation.

**Readiness recommendation:** do not begin leakage-safe six-class
evaluation yet. Preserve the baseline, obtain authoritative capture/export
provenance and resolve the legitimate row mismatch without rescanning the
large PCAP, and obtain multiple independently identified flood captures or
sessions.

## 1. Recovered package contents inspected

The recovered package inventory includes:

- `Data/README.md`
- `requirements.txt`
- `code/processingdata_ml.py`
- `code/parser/rawparsing_normal.py`
- `code/parser/rawparsing_augmented.py`
- `Data/PCAP/`: six raw PCAP/PCAPNG files
- `Data/CSV/`: six source feature CSV files
- `Data/FINAL_CSV/`: combined, reduced and augmented dataset CSV variants

The recovered file search found no other README or Markdown documentation,
JSON/YAML/INI/TOML configuration, shell/batch export script, or explicit
capture/session manifest. This is a statement about the contents of the
recovered package, not the complete upstream project or external dataset
website.

### What the package documents

`Data/README.md` describes MQTTset as an IoT/MQTT dataset and describes a
smart-home network, broker, topics and sensor behaviors. It says:

- MQTT traffic comes from an IoT setting using Eclipse Mosquitto.
- The broker is identified in the README as `10.16.100.73` on clear-text
  port 1883.
- The network is described in prose as having eight sensors, while the
  displayed sensor table contains ten entries. This internal discrepancy is
  not resolved in the recovered documentation.
- The PCAP folder holds raw network data, the CSV folder holds features
  extracted from PCAPs using TShark, and the final CSV folder holds
  combined datasets for machine learning.
- The README links generally to IoT-Flock and MQTTSA as tools/frameworks.

The README does **not** document the historical TShark version, command
line, display filter, decode-as mapping, field list, occurrence/aggregation
settings, output format options, CSV missing-value policy, or how rows map
back to PCAP frames.

## 2. PCAP-to-CSV conversion and preprocessing scripts

No PCAP-to-CSV extraction script or command was found in the recovered
package. The scripts inspected operate on CSV files that already exist:

- `code/parser/rawparsing_normal.py` reads the six named source CSVs,
  fills null values with zero, assigns target labels, concatenates and
  shuffles rows, removes fields including `frame.number`, `frame.time_epoch`
  and `tcp.stream`, and writes a combined CSV.
- `code/parser/rawparsing_augmented.py` likewise reads the source CSVs and
  creates train/test augmented datasets. Its flood section repeatedly
  appends `df_flood.head(500)` 4,000 times before slicing the repeated rows
  into training/testing portions. This is row replication for augmentation,
  not evidence of additional traffic captures or independently generated
  sessions.
- `code/processingdata_ml.py` reads pre-existing `train70_reduced.csv` and
  `test30_reduced.csv` (and includes a commented alternative reading
  `mqttdataset.csv`) for model processing. It does not invoke TShark.
- `requirements.txt` lists Python/ML libraries; it gives no TShark version
  or PCAP-export configuration.

Accordingly, the README supports the general claim that TShark was used to
produce CSV features, but the recovered scripts do not reproduce or
parameterize that export. Exact historical extraction behavior is unknown.

## 3. Legitimate CSV-to-PCAP row discrepancy

### Verified and previously reported counts

| Item | Count | Evidence |
|---|---:|---|
| `Data/CSV/legitimate_1w.csv` rows | 11,915,716 | Previously scanned source CSV; `frame.number` spans 1 through 11,915,716 with no duplicate frame-number rows within that CSV |
| `Data/PCAP/capture_1w.pcap` frames | 9,889,928 | Previously completed streaming frame-count check, supplied in the prior investigation record; not rerun here |
| Difference (CSV rows minus reported PCAP frames) | **2,025,788** | Arithmetic from the two counts above |

The PCAP is approximately 1.09 GB. The previous non-streaming/full attempt
reported a memory allocation error; a streaming frame count succeeded. This
investigation did **not** open, parse, or rescan that PCAP.

### Evidence found about the discrepancy

- The README describes CSVs as features extracted from PCAPs, but gives no
  one-row-per-frame rule and no row-selection/export settings.
- The recovered CSV-processing scripts read `legitimate_1w.csv`; they do
  not create it from `capture_1w.pcap`.
- The legitimate CSV's own frame-number field is sequential through
  11,915,716. This verifies the CSV's row/frame-number population, not that
  its frame numbers refer to the recovered PCAP's frame numbering.
- The filename pairing is plausible based on the `1w` names and README's
  structure, but exact provenance/alignment is not established by the
  recovered scripts.
- No version manifest, row mapping, checksum-to-export record, or
  frame-index mapping explaining the difference was found.

### Unknown; no cause is asserted

The package does not establish whether the two files came from different
revisions/capture runs, whether the CSV was generated from a larger or
combined input, whether CSV export duplicated/selected rows, or whether the
reported PCAP count corresponds to an incomplete/different file. These are
possible lines of investigation, not findings. No explanation for the
2,025,788-row difference is verified.

To resolve the discrepancy without rescanning the large PCAP, seek
authoritative upstream checksums/version history, original extraction logs,
row-to-frame mappings, or a published package record tying this exact
CSV and PCAP revision together. Reproduce the historical exporter only on a
smaller capture where permitted, or use already-produced metadata. Do not
infer a correction from the numeric difference alone.

## 4. Flood-related files and generation evidence

### Recovered flood-named assets

A recursive filename search of the recovered package found exactly:

- `Data/PCAP/capture_flood.pcap`
- `Data/CSV/flood.csv`

The `Data/FINAL_CSV` directory contains combined/reduced/augmented dataset
files rather than separately named flood captures. Their flood-labeled rows
are derived dataset content; they are not additional raw flood PCAPs or
independent flood sessions.

The README lists “Flooding” among general PCAP and CSV categories, but does
not describe how the flood attack was generated. The augmentation script
repeats the first 500 rows of the existing `flood.csv` 4,000 times. That
creates copies in a prepared dataset and cannot increase the number of
independent network groups.

### Flood experiment details not documented

The recovered README/scripts do not specify:

- The flood command, tool options, attack rate, duration, or start/stop time.
- How many MQTT clients generated the flood.
- How many TCP connections or independent attack sessions were created.
- Whether multiple flood sessions or capture runs were collected.
- A capture/session ID, attack-run ID, client-to-stream mapping, or
  independent group label.

The README's smart-home sensor count and MQTTSA reference are general
dataset context; neither establishes the number of clients or sessions in
the flood attack. No flood-generation script was found in the recovered
package.

Previously verified PCAP/CSV evidence for the flood pair:

| Source | Rows/frames | TCP streams | Additional identity evidence |
|---|---:|---:|---|
| `capture_flood.pcap` | 613 total frames; 303 TShark-identified MQTT frames | 1 | TShark 4.6.9 streaming count completed successfully in the prior PCAP investigation |
| `flood.csv` | 613 rows | 1 distinct `tcp.stream` | CSV has frame timestamps and endpoint fields; only one non-empty MQTT client ID was observed and it appears on one row; 612 client-ID rows are blank |

The CSV identity scan previously reported `frame.time_epoch` from
1591954552.210770 to 1591954759.619093, an observed span of about 207.4
seconds. This is the timestamp span of the CSV rows, not a documented
capture duration; capture start/end buffering and clock semantics are not
specified.

## 5. Available identity and session metadata

The six source CSVs contain `frame.number`, `frame.time_epoch`, `tcp.stream`,
`ip.src`, `ip.dst`, `tcp.srcport`, `tcp.dstport`, `mqtt.clientid`,
`mqtt.protoname` and `mqtt.ver`. These fields support candidate frame,
stream, endpoint, timestamp and client grouping. The recovered package
contains no explicit capture/session identifier or mapping that makes those
candidates verified independent groups.

For flood specifically, the available CSV/PCAP analysis found one TCP
stream, one bidirectional endpoint conversation, one populated client-ID
value, and one observed UTC hour/day bucket. Client ID is missing on nearly
all flood CSV rows. The package does not show how the populated CONNECT
client ID relates to every packet or whether any stream is an independent
attack session.

`test30_reduced.csv` and other final dataset variants are prepared/combined
data products, not additional raw flood captures. They do not provide
capture/session metadata for the flood source in the recovered package.

## 6. Verified findings vs. unresolved assumptions

### Verified from recovered files or prior recorded measurements

- The recovered package includes six raw PCAP/PCAPNGs and six source CSVs;
  the only flood-named raw files are `capture_flood.pcap` and `flood.csv`.
- The README says TShark was used to extract CSV features and describes
  final-dataset combinations.
- The recovered Python scripts consume CSVs; the flood augmentation code
  repeats existing flood rows rather than generating new packets.
- Previously verified flood counts are 613 PCAP frames, 303 MQTT frames,
  one TCP stream, 613 CSV rows and one CSV stream.
- The legitimate CSV has 11,915,716 rows; the earlier, successful streaming
  count of the corresponding-named PCAP was 9,889,928 frames. Their
  difference is 2,025,788.
- The large PCAP was not rescanned during this investigation.
- Source CSVs expose candidate identity fields but no explicit
  capture/session ID.

### Unknown or not established

- Why the legitimate CSV has 2,025,788 more rows than the reported PCAP
  frame count, and whether the paired files are exact revisions of one
  another.
- Historical TShark version, export options, display filter, decode-as,
  CSV row policy and exact CSV-to-frame alignment.
- Flood client count, TCP connection count during the attack, generation
  command, duration and number of independent sessions.
- Whether the one observed flood stream corresponds to one complete
  capture/session, whether there are additional flood captures outside the
  recovered package, or whether other classes share capture/device
  sessions.
- Whether the README's stated eight sensors or its ten table entries is
  the intended network count.

No assumption above should be treated as verified provenance.

## 7. Recommended next steps

1. **Resolve legitimate provenance without rescanning the large PCAP.**
   Request upstream release metadata, checksums, extraction logs or
   row/frame mappings for the exact `capture_1w.pcap` and
   `legitimate_1w.csv` versions. Preserve the reported 2,025,788 difference
   as unresolved until evidence accounts for it.
2. **Seek flood-generation provenance.** Request the authors' attack
   command/configuration, client and connection counts, capture duration,
   session/run IDs, and any separate flood PCAPs or capture logs.
3. **Obtain additional independently labeled flood groups.** More rows
   copied from `flood.csv` or another split of the same stream do not
   establish independent group support.
4. **Build a provenance map only from evidence.** If external metadata
   links frames/streams to capture, session, device and attack run, preserve
   those IDs separately from model features and validate their coverage by
   class.
5. **Keep the baseline and source data unchanged.** Do not begin a
   six-class leakage-safe evaluation until independent groups and support
   for each class—especially flood—are demonstrated.

## Final Phase 3B readiness recommendation

**Defer leakage-safe six-class model evaluation.** The recovered archive
confirms one observed flood stream and does not document independent flood
sessions or attack-generation details. The legitimate CSV-to-PCAP count
discrepancy also remains unexplained. Continue with provenance recovery and
additional independently identified flood data; do not treat row
augmentation or a random row split as a substitute for independent capture
groups.
