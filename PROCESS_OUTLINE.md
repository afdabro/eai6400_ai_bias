# Biometric Authentication Process Outline

## Core Process 1: Model Development
### Execution Flow
1) Batch Enrollment (1.1)
2) Calibration (1.2)
3) Visualization (Calibration run of 1.3)
4) Evaluation (1.4)
5) Visualization (Evaluation run of 1.3)

Gate Policy:
- Step 3 is required before Step 4.
- Evaluation may proceed only after calibration visualization outputs are reviewed and approved.
- Approval authority: Project Lead (or designated reviewer).
- Minimum approval criteria:
  - ROC and score distribution plots are generated and readable.
  - Calibration metrics include AUC, FMR, and FNMR at selected `tau`.
  - Selected `tau` and risk tradeoff are documented in `plot_manifest.calibration.json`.

### 1.1) Batch Enrollment
Purpose:
- Create per-user reference templates and produce downstream calibration/test splits from the same processed pipeline.

Controls:

| Control | Purpose | Requirement | Implementation |
| --- | --- | --- | --- |
| Data Minimization | Reduce privacy risk from sensitive biometric data. | Persist only data required for verification outcomes. | Store only `user_id` and `template_embedding`; do not persist raw enrollment images after template generation. |
| Input Validation | Prevent low-quality or malformed enrollment records. | Accept only records with valid identity and usable image inputs. | Reject records missing `user_id` or valid `images[]`; log rejection reason. |
| Template Protection | Protect biometric templates from unauthorized disclosure. | Templates must be protected at rest. | Encrypt `templates.parquet` in storage using approved encryption configuration. |
| Access Control | Limit enrollment operations to authorized actors. | Enrollment and template write operations must be restricted. | Run enrollment with least-privilege credentials and restricted storage permissions. |
| Audit Logging | Enable traceability and post-run review. | Capture operational metadata without exposing sensitive biometric content. | Log run timestamp, processed/failed record counts, and failure reasons; exclude raw images and embeddings from logs. |

Inputs:
- `enrollment_batch[]`, where each record contains:
  - `user_id`
  - `images[]` (list of image file paths)
- `split_config` (enrollment/calibration/test split rules)
  - required minimums per `user_id`:
    - `min_enrollment_samples`
    - `min_calibration_samples`
    - `min_test_samples`

Method:
1. Validate input records and apply `split_config` to assign each image to `enrollment`, `calibration`, or `test`.
2. For each valid image, extract one embedding and persist split membership metadata.
3. For each `user_id`, compute `template_embedding = mean(enrollment_split_embeddings)`.
4. Write template and split artifacts for downstream stages.

Outputs:
- `templates.parquet` with columns:
  - `user_id`
  - `template_embedding`
- `calibration_probes.parquet` with columns:
  - `user_id`
  - `probe_embedding`
- `test_probes.parquet` with columns:
  - `user_id`
  - `probe_embedding`
- `split_manifest.json` (split rules and counts)
  - required fields include:
    - `schema_version`
    - `split_config`
    - `per_user_split_counts`
    - `excluded_users`

Success Criteria:
- `templates.parquet` is created.
- `calibration_probes.parquet` and `test_probes.parquet` are created.
- One template row exists for each included `user_id` after exclusions.
- Per-user split counts satisfy `min_enrollment_samples`, `min_calibration_samples`, and `min_test_samples` for included users.
- No null `template_embedding` values are written.

Failure Handling:
- If a record is missing `user_id` or valid images, skip the record and log the reason.
- If any user fails required split minimums, exclude that user and log the reason.
- If any split is empty after assignment after exclusions, stop and return an error.
- If all records fail validation, stop and return an error.

### 1.2) Calibration
Purpose:
- Select and justify an operating threshold (`tau`) using calibration data and target risk tolerance.

Controls:

| Control | Purpose | Requirement | Implementation |
| --- | --- | --- | --- |
| Input Validation | Ensure calibration results are based on usable, correctly labeled data. | Accept only probes with valid `user_id` and valid `probe_embedding` values. | Reject invalid probe records and log rejection counts and reasons. |
| Data Minimization | Limit exposure of biometric data during calibration. | Persist only derived scores and aggregate metrics required for threshold selection. | Do not persist raw probe inputs in calibration outputs. |
| Access Control | Restrict threshold-setting operations to authorized users/processes. | Calibration execution and output write access must be controlled. | Run calibration with least-privilege permissions for data access and artifact storage. |
| Artifact Integrity | Prevent unauthorized modification of threshold artifacts. | Threshold and metrics outputs must be tamper-evident. | Write versioned output artifacts and include run metadata (timestamp/config version). |
| Audit Logging | Support review and reproducibility of threshold decisions. | Capture enough run metadata to reproduce threshold selection. | Log dataset version, target FMR, selected `tau`, and summary metric values. |

Inputs:
- `templates.parquet`
- `calibration_probes.parquet` (`user_id` + `probe_embedding`)
- `target_fmr`
- `calibration_minimums`:
  - `min_genuine_pairs`
  - `min_impostor_pairs`

Method:
1. Validate calibration inputs and probe records.
2. Compute genuine and impostor similarity scores from `probe_embedding` against `templates.parquet`.
3. Compute calibration metrics (including ROC, AUC, FMR, FNMR).
4. Select recommended threshold `tau` to satisfy `target_fmr`.
   - tie-breaker rule: if multiple thresholds satisfy `target_fmr`, choose the threshold that minimizes FNMR (equivalently maximizes TPR).
5. Record threshold decision details and calibration metrics.

Outputs:
- `threshold.json` (`tau`)
  - required fields include:
    - `schema_name`
    - `schema_version`
    - `tau`
    - `target_fmr`
    - `selection_method`
    - `run_id`
- `calibration_metrics.json`
  - required fields include:
    - `schema_name`
    - `schema_version`

Success Criteria:
- `threshold.json` and `calibration_metrics.json` are created.
- Calibration set meets minimum sample adequacy:
  - `min_genuine_pairs`
  - `min_impostor_pairs`
- Selected `tau` satisfies the configured `target_fmr` on calibration data.
- Metrics include at minimum AUC, FMR, and FNMR at selected `tau`.
- `threshold.json` includes `schema_name` and `schema_version`.
- `threshold.json` includes `tau`, `target_fmr`, `selection_method`, and `run_id`.
- `calibration_metrics.json` includes `schema_name` and `schema_version`.

Failure Handling:
- If required inputs are missing or invalid, stop and return an error.
- If minimum genuine/impostor pair counts are not met, stop and return an insufficiency error.
- If calibration data is insufficient to estimate reliable metrics, stop and log the reason.
- If no threshold satisfies `target_fmr`, return an explicit warning and select the threshold with the lowest achievable FMR; if tied, apply the FNMR tie-breaker rule.

### 1.3) Visualization (Reusable Process)
Purpose:
- Generate a consistent diagnostic plot suite from standardized metrics artifacts for either calibration or evaluation.

Controls:

| Control | Purpose | Requirement | Implementation |
| --- | --- | --- | --- |
| Input Validation | Ensure plotting receives valid metrics artifacts. | Accept only schema-valid `calibration_metrics.json` or `evaluation_metrics.json`. | Validate artifact type/version and required fields before plotting. |
| Reproducibility | Keep visual outputs traceable to metric inputs and plotting configuration. | Plot runs must record input artifact references and plotting config version. | Save plot manifest with input artifact path/hash and plotting settings. |
| Access Control | Restrict write access to generated diagnostic artifacts. | Plot output paths must be writable only by authorized process identities. | Use least-privilege output permissions and controlled artifact paths. |
| Audit Logging | Support review of visualization generation behavior. | Log plot run metadata and generation status. | Record timestamp, artifact type, plot set generated, and errors/warnings. |

Inputs:
- `metrics_input` (one of):
  - `calibration_metrics.json`
  - `evaluation_metrics.json`
- `plot_config` (optional; defaults applied if omitted)

Method:
1. Validate `metrics_input` schema and version.
2. Map standardized metrics fields to plotting inputs.
3. Generate stage-appropriate diagnostic plot suite.
4. Write stage-scoped plots and plotting manifest artifacts.

Outputs:
- if input is `calibration_metrics.json`:
  - `plots/calibration/` (ROC, score distributions, confusion matrix, and stage-appropriate diagnostics)
  - `plot_manifest.calibration.json` (input reference, config, generated plot list, review status)
- if input is `evaluation_metrics.json`:
  - `plots/evaluation/` (ROC, score distributions, confusion matrix, and stage-appropriate diagnostics)
  - `plot_manifest.evaluation.json` (input reference, config, generated plot list)

Success Criteria:
- Stage-scoped plots and stage-scoped manifest are generated.
- Plot set is complete for the detected metrics artifact type.
- No schema or rendering errors occur.

Failure Handling:
- If `metrics_input` is missing/invalid, stop and return an error.
- If required fields for a plot are absent, skip that plot and log a warning.
- If all plots fail generation, mark run failed and return error details.

### 1.4) Evaluation
Purpose:
- Evaluate verification performance on a held-out test split using the fixed calibrated threshold.

Controls:

| Control | Purpose | Requirement | Implementation |
| --- | --- | --- | --- |
| Input Validation | Ensure evaluation metrics are computed from valid data. | Accept only records with valid `user_id` and `probe_embedding`. | Reject invalid probe records and log rejection counts and reasons. |
| Data Minimization | Limit sensitive data exposure in reporting. | Persist aggregate metrics/plots only; avoid raw biometric content in outputs. | Output only summary metrics and plots derived from scores. |
| Threshold Integrity | Ensure evaluation uses the approved calibration threshold. | `tau` must be loaded from `threshold.json` without manual override in run. | Read `tau` from artifact and log threshold artifact version/hash. |
| Access Control | Restrict evaluation artifact generation to authorized actors. | Metric and plot outputs must be written by approved process identities only. | Run with least-privilege permissions for read/write paths. |
| Audit Logging | Preserve reproducibility of evaluation results. | Log test dataset version, threshold version, and metric summary. | Write run metadata with timestamp and artifact references. |

Inputs:
- `templates.parquet`
- `threshold.json`
  - required fields:
    - `schema_name`
    - `schema_version`
- `test_probes.parquet` (`user_id` + `probe_embedding`)
- `plot_manifest.calibration.json` with review status = `approved`

Method:
1. Validate evaluation inputs and load fixed threshold `tau` from `threshold.json`.
2. Verify `plot_manifest.calibration.json` review status is `approved`.
3. Compute similarity scores from `probe_embedding` against `templates.parquet`.
4. Apply threshold `tau` to produce verification decisions.
5. Compute evaluation metrics in the standard metrics schema.

Outputs:
- `evaluation_metrics.json` (AUC, FMR, FNMR, confusion matrix at `tau`)
  - required fields include:
    - `schema_name`
    - `schema_version`
    - `run_id`
    - `threshold_ref`
    - `dataset_ref`
    - `n_samples`
    - `auc`
    - `fmr`
    - `fnmr`
    - `confusion_matrix`
  - confusion matrix convention:
    - label order: `[genuine, impostor]`
    - positive class semantics: `genuine` is the positive class

Success Criteria:
- `evaluation_metrics.json` is generated.
- Metrics include at minimum AUC, FMR, FNMR, and confusion matrix at `tau`.
- Evaluation runs on held-out `test_probes.parquet` only.
- `evaluation_metrics.json` includes `schema_name` and `schema_version`.
- `evaluation_metrics.json` includes `run_id`, `threshold_ref`, `dataset_ref`, `n_samples`, `auc`, `fmr`, `fnmr`, and `confusion_matrix`.
- Confusion matrix follows the declared label order and positive-class semantics.

Failure Handling:
- If `threshold.json` is missing/invalid, stop and return an error.
- If calibration visualization review is not `approved`, stop and return a gating error.
- If test probes are missing/invalid or insufficient, stop and log the reason.
- If metric generation fails, mark run failed and return error details.


## Core Process 2: Authentication Request (Production-Style)
### Execution Flow
1) Authentication Request (2.1)

### 2.1) Authentication Request (Production-Style)
Purpose:
- Evaluate a single claimed identity against enrolled templates using the fixed decision threshold.

Controls:

| Control | Purpose | Requirement | Implementation |
| --- | --- | --- | --- |
| Input Validation | Prevent invalid or incomplete authentication requests. | Accept only requests with valid `claimed_user_id` and decodable `image` input. | Reject malformed requests and return an explicit error reason. |
| Threshold Integrity | Ensure consistent production decisioning. | Authentication must use `tau` from `threshold.json` without runtime manual override. | Load threshold artifact at request time and log threshold artifact version/hash. |
| Access Control | Restrict use of biometric templates and decision endpoint. | Only authorized services/users may access templates and invoke authentication. | Enforce least-privilege access for endpoint and template store. |
| Data Minimization | Limit sensitive data retention during request handling. | Do not persist raw request images beyond transient processing needs. | Process image in-memory and persist only minimal decision metadata. |
| Audit Logging | Support traceability and incident review. | Log request outcome metadata without storing raw biometric content. | Record timestamp, claimed identity, score, decision, and error codes; exclude raw image/embedding payloads. |

Inputs:
- `claimed_user_id`
- `image`
- `templates.parquet`
- `threshold.json`

Method:
1. Validate request fields and load `tau` from `threshold.json`.
2. Extract embedding from input `image`.
3. Retrieve template for `claimed_user_id` from `templates.parquet`.
4. Compute similarity score between request embedding and claimed template.
5. Apply threshold `tau` to return `ALLOW` or `DENY`.
6. Log request outcome metadata.

Outputs:
- `ALLOW` or `DENY`
- similarity score

Success Criteria:
- A deterministic decision (`ALLOW` or `DENY`) is returned for each valid request.
- Returned score is numeric and corresponds to the evaluated claim.
- Decision is based on threshold loaded from `threshold.json`.

Failure Handling:
- If `claimed_user_id` is not found, return `DENY` with reason code.
- If input image is invalid or embedding extraction fails, return `DENY` with reason code.
- If templates or threshold artifacts are missing/invalid, return an error and mark request as failed.
