# Sources and acquisition (download only if missing)
Public dataset bytes are not in the accessible research ZIPs. The candidate CSV contains recovered hashes and members, NOT pixels. Reuse existing IEEE data_cache and archive files first. These source links are from the archived paper and dataset card; check license/version before acquisition. Do not import whole datasets as one class.

| Source | Publisher link | Use / caution |
|---|---|---|
| RDD2022 | https://doi.org/10.6084/m9.figshare.21431547.v1 | D40 potholes, D00/D10/D20 cracks need manual infrastructure adjudication. |
| QR4Change | https://doi.org/10.17632/zndzygc3p3.2 | Garbage positives, inspect rights; no-garbage is not unknown. |
| Bangladesh dumping | https://doi.org/10.17632/rkh7nz2rcp.1 | External test only, CC BY-NC; no commercial use without permission. |
| Dhaka cleanliness | https://doi.org/10.17632/23j6fftdyz.1 | Diagnostic cleanliness only. |
| Wikimedia | https://commons.wikimedia.org/wiki/Commons:Reuse | Per-image URLs and attribution supplied for streetlight damage and leakage; check original license. |
| Rahman manhole | https://doi.org/10.17632/7zzcmv2wz7.1 | Open vs intact; manually verify. Preserve historical held-out set. |
| DhakaPAKHI | https://doi.org/10.6084/m9.figshare.32899151.v1 | Aerial road/manhole diagnostic only; not a citizen-photo substitute. |
| RoadDamageVision | https://doi.org/10.17632/ypm4h4z25c.3 | Infrastructure/cracks candidate; manual review, preserve historical holdouts. |
| Italian roads | https://doi.org/10.5281/zenodo.18528034 | Independent pothole test. |
| HRP4K | https://doi.org/10.5281/zenodo.17522874 | Independent pothole diagnostic. |
| Kent | https://doi.org/10.17632/tp95cdvgm8.1 | Pothole positive-only diagnostic. |
| Own consented local photographs | local collection | Needed for independent six-category field evaluation; no GPS overlays, no private info, group by incident. |

For missing archives, use the publisher's official versioned download interface and point the resolver at the downloaded archive or extracted directory. For Rahman/road damage/new samples use `additional_review_template.csv`; populate sha256, unique id, source, member, label, split, group, license, path and explicit approval. Add truly unrelated/clear non-issue examples as `unknown`, not all binary negatives. Historical test items stay test-only; do not train on private Paper 913 field observations. Never mix different pictures of a single incident across partitions.
