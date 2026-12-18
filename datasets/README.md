# Civic Lens training data

Download CivicLens-training-2436.zip from the GitHub release. Verify SHA256SUMS before extracting into a clean directory. Avoid overwriting the original working dataset.

Each row of training.csv links a JPEG to its source, attribution and license. The original SHA-256 identifies the source. Verify the bundled resized, orientation-normalized, metadata-stripped JPEG against export_sha256. Images remain under their individual terms, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) or [CC BY 2.0](https://creativecommons.org/licenses/by/2.0/). Retain credits and indicate changes on redistribution. Full annotations are in dataset_manifest.jsonl. Pothole YOLO labels use class 0 and match images by filename stem. The separate aux-litter collection contains 36 UAVVaste detection examples with its own local class 0 for rubbish. It is excluded from complaint classification.

The 2,436 training-pool images include publisher labels and visually screened negatives, including concrete detail crops. Ground truth covers five classes only. Broken lamps and active leaks use provisional research references outside this archive. The development split shares source groups and cannot establish incident-level generalization. No independent evaluation, user uploads, database dumps or rights-unclear quarantine images are included.

package.py reproduces this archive from the original local authoring workspace. It requires the full private manifests. The download is sufficient for the supervised training pool.
