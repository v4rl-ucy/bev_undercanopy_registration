---
venue: IROS
year: 2024
repo: VIS4ROB-lab__bev_undercanopy_registration
url: https://github.com/v4rl-ucy/bev_undercanopy_registration
commit: 13f1b92
paper: "Temporal- and Viewpoint-Invariant Registration for Under-Canopy Footage using Deep-Learning-based Bird's-Eye View Prediction"
languages: Python
ros: none
upstream_docker: none
replication_files: Dockerfile, docker/fetch_data.py, docker/run_demo.py
base_image: python:3.10-slim-bookworm
gpu_required: "no"
data: "downloaded, 1.2 GB out of the authors' 31 GB (Zenodo 14957101 and 13900977 by HTTP ranges, BEV images from Google Drive); no account needed"
demo: "authors' three command_*.py scripts, unchanged, from the released sparse models and BEV images to the camera and tree errors of Tables I to VI; default: Opposite Viewpoints"
run_command: docker build -t bev-registration:demo . && python3 docker/fetch_data.py <data> && docker run --rm -v <data>:/data:ro bev-registration:demo
result: partial
result_detail: "Opposite Viewpoints: median tree errors equal to the paper (0.261 and 0.456 m), camera RMSE 0.860 and 0.419 m vs 0.60 and 0.30 m (limit +0.10 m, FAIL), medians of the same errors 0.658 and 0.304 m; apple-farm cases run with ground-truth BEVs because the predicted ones are not released: tree errors 0.162 to 0.174 m, camera errors above the limit"
fixes: "COLMAP 3.8 from Debian 12; only the imported packages, at the versions of requirements.txt; data laid out under the hard-coded paths; step 1 taken from the shipped CSV; views: base image list taken from the model folder and CSV moved to the offset of the config; upstream code unchanged"
image_size: 2.6 GB
build_minutes: 5
work_minutes: 115
date: "2026-12-24"
---

## Summary

The repository aligns sparse COLMAP models of the same orchard or park, taken in other seasons or from other directions, using tree
positions seen in bird's-eye-view (BEV) images and the ground points. The three experiments of the paper ran from start to end with the authors' scripts,
parameters and sparse models. The result is **partial**: the camera errors are above our limits.

- **Opposite Viewpoints: the tree errors of Table VI are reproduced to the millimetre** (0.261 m, 0.456 m, both together 0.318 m). This is the one
  experiment for which the authors released the BEV images predicted by their network.
- **The camera errors do not meet the criterion**, which was fixed before the first run and uses the metric named in the paper: translation RMSE
  0.860 m and 0.419 m, against 0.60 m and 0.30 m in Table V.
- **The camera errors of the paper look like medians, not RMSE and means.** The medians of the same per-camera errors are 0.53 and 0.54 deg (paper:
  0.53 and 0.54) and 0.66 and 0.30 m (paper: 0.60 and 0.30). The lower bounds quoted in Section V-B point the same way (see Result). This is
  our reading; the paper says RMSE and Mean Rotation Error.
- **The two apple-farm experiments ran with other inputs than the paper's.** The predicted summer BEVs are not released, so the
  released ground-truth BEVs were used for the query models. Tree errors are 0.16 to 0.17 m, in the range of the paper
  (0.12 to 0.28 m); camera errors are mostly larger.
- The BEV network is not in the repository and no weights are linked. It was not run.

## Repository

- `Apple-Farm/command_{andreas,diffseasons,perpendicular_views}.py`: one script per experiment; each starts about 25 processes.
- `Apple-Farm/src`: GPS alignment, tree positions from the BEVs, trunk and ground extraction, ICP, loop and batch alignment.
- `Apple-Farm/evaluation`: camera and tree errors.
- `Apple-Farm/config/*.json`: the parameters of each experiment.
- `Apple-Farm/methodcompare_*.py`: the baselines. They need clouds cut by hand in CloudCompare, which are not released.

What is public, without an account (checked 2026-12-24):

| Data | Where | Size | Used |
| --- | --- | --- | --- |
| Apple farm: sparse models, ground-truth poses, image lists | Zenodo 14957101 | 3.0 GB (two zip files) | yes, without the COLMAP databases |
| Apple farm: ground-truth BEVs (winter, summer north, summer east) | Google Drive | 2222 small PNG files | yes |
| Apple farm: photographs | Google Drive | 3759 files | no |
| Park: sparse models, poses, ground-truth and predicted BEVs, photographs | Zenodo 13900977, a draft that opens only with the link in the README | 28.1 GB (one zip file) | 627 MB of it |
| Predicted BEVs of the apple farm in summer; network weights | not found | - | - |

## Steps

1. **Paper and criterion.** Target: column "Ours" of Tables I to VI. Criterion, written before the first run: for every query model, camera translation
   RMSE at most 0.10 m above the paper, mean rotation error at most 0.15 deg above, median 3D tree error at most 0.10 m above, and no step with an error code.
   It was not changed afterwards.
2. **Data.** The zip files allow range requests, so `docker/fetch_data.py` takes only the files that the pipeline reads: 1.2 GB instead of 31 GB.
   The skipped parts are the photographs and the COLMAP databases.
3. **Step 1 of the pipeline (GPS and gimbal angles from the photographs)** is replaced by the authors' `Images_LV95_batches.csv`. Check: the
   authors' `collect_transform_image_data.py` was run on the headers of 12 photographs of the park, and all six values were
   identical to the shipped file. Step 2 (COLMAP reconstruction, hours) is skipped, as the README says when the models are provided.
4. **Image.** Python 3.10 and COLMAP 3.8, the versions of the README. COLMAP 3.9 replaced the options `--robust_alignment` and `--robust_alignment_max_error` by `--alignment_max_error`; the authors note this in a comment of `transform_shifted_LV95.py`.
   Of the 208 lines in `requirements.txt`, only the packages that are imported are installed, at the versions given there.
5. **Opposite Viewpoints** ran at the first attempt. Tree errors equal to the paper, camera RMSE above the limit. After this run the demo
   also prints the medians, for information; they do not count for PASS or FAIL.
6. **Different Seasons.** The script asks for `bev_dynamic_kastelhof_summer`, which is not released. The demo uses
   `BEV_Kastelhof_Summer_north_gt`, the alternative that the authors left as a comment in the script.
7. **Perpendicular Viewpoints.** The first start stopped in our wrapper: `image_list_winter.txt` is missing in this archive. The list of the base model is used instead (the pipeline reads
   the file but does not use its content). The shipped CSV file was written with the coordinate offset of the park, not with the one in
   `config_perpendicular_views.json`. The demo moves it to the offset of the config, which is what step 1 would write: the 967
   images shared with the other apple-farm file then have identical coordinates.
8. **Repeat.** All three experiments ran twice, with identical printed errors. The second run of Opposite Viewpoints used the default command, with the default user of the image (not root).

## Result

Final stage (batch aligned). "Limit" is the pass criterion.

| Experiment, query model | BEV of the query | Camera RMSE [m]: ours / paper (limit) | Mean rotation error [deg]: ours / paper (limit) | Median tree error [m]: ours / paper (limit) | Result |
| --- | --- | --- | --- | --- | --- |
| Opposite, Submodel 1 | network (authors) | **0.860** / 0.60 (0.70) | **0.767** / 0.53 (0.68) | 0.261 / 0.261 (0.361) | FAIL |
| Opposite, Submodel 2 | network (authors) | **0.419** / 0.30 (0.40) | 0.549 / 0.54 (0.69) | 0.456 / 0.456 (0.556) | FAIL |
| Seasons, summer | ground truth | **4.532** / 0.44 (0.54) | 0.620 / 0.74 (0.89) | 0.162 / 0.284 (0.384) | FAIL |
| Perpendicular, east | ground truth | **0.426** / 0.22 (0.32) | **1.352** / 0.30 (0.45) | 0.167 / 0.118 (0.218) | FAIL |
| Perpendicular, north | ground truth | **0.362** / 0.26 (0.36) | **0.403** / 0.18 (0.33) | 0.174 / 0.196 (0.296) | FAIL |

Values above the limit are in bold.

**Medians of the same camera errors** (not part of the criterion):

| | Translation [m]: median / RMSE / paper | Rotation [deg]: median / mean / paper |
| --- | --- | --- |
| Opposite, Submodel 1 | 0.658 / 0.860 / 0.60 | 0.531 / 0.767 / 0.53 |
| Opposite, Submodel 2 | 0.304 / 0.419 / 0.30 | 0.538 / 0.549 / 0.54 |
| Opposite, both together | 0.421 / 0.617 / 0.40 | 0.537 / 0.628 / 0.54 |
| Lower bound, east (Section V-B) | 0.079 / 0.099 / 0.08 | 0.149 / 0.146 / 0.15 |
| Lower bound, north (Section V-B) | 0.152 / 0.277 / 0.15 | 0.185 / 0.229 / 0.19 |
| Seasons, summer (other BEVs) | 0.321 / 4.532 / 0.44 | 0.500 / 0.620 / 0.74 |
| Perpendicular, east (other BEVs) | 0.283 / 0.426 / 0.22 | 1.552 / 1.352 / 0.30 |
| Perpendicular, north (other BEVs) | 0.221 / 0.362 / 0.26 | 0.382 / 0.403 / 0.18 |

The lower bound aligns the query model directly with its ground-truth poses, so it uses no BEV and tests only the metric: both
translations and both rotations match the medians. `evaluation/error_integrate.py` also takes the median, in the commented part that joins the camera
errors of the two submodels. In Different Seasons an RMSE of 0.44 m is not possible with the released model: the lower bound itself is 4.41 m, because a few cameras
of the summer model are far off (14 of 364 by more than 1 m, the worst by 77 m).

**Stages** (Table VII, median 3D tree error in m; east and north with ground-truth BEVs):

| | GPS only | Initial | Loop | Batch |
| --- | --- | --- | --- | --- |
| East: ours / paper | 90.633 / 90.430 | 1.252 / 1.412 | 0.193 / 0.180 | 0.167 / 0.118 |
| North: ours / paper | 99.447 / 99.429 | 3.751 / 2.996 | 0.219 / 0.200 | 0.174 / 0.196 |
| Opposite, Submodel 1: ours | 6.771 | 2.747 | 0.280 | 0.261 |
| Opposite, Submodel 2: ours | 5.514 | 1.224 | 0.641 | 0.456 |
| Seasons: ours | 99.398 | 3.564 | 0.229 | 0.162 |

As in the paper, the loop alignment brings most of the improvement and the batch alignment a little more.

Output of the default demo, in the version of this folder (the first version ended with `RESULT: FAIL`; the translation errors change a little from run to run, see the reviewer note):

```
[demo] andreas  Submodel 1   GPS only     camera    5.320 m  2.971 deg   trees    6.771 m
[demo] andreas  Submodel 1   lower bound  camera    0.236 m  0.469 deg   trees      nan m
[demo] andreas  Submodel 1   ours         camera    0.857 m  0.767 deg   trees    0.261 m
[demo] andreas  Submodel 1   ours, median camera    0.658 m  0.531 deg   trees    0.261 m
[demo] andreas  Submodel 1   paper        camera    0.600 m  0.530 deg   trees    0.261 m
[demo] andreas Submodel 1: median tree error by stage [m]: colmap_init 6.771, initial aligned 2.747, loop aligned 0.280, batch aligned 0.261
[demo] andreas Submodel 1: camera translation RMSE 0.857 m, limit 0.700: FAIL
[demo] andreas Submodel 1: mean camera rotation error 0.767 deg, limit 0.680: FAIL
[demo] andreas Submodel 1: median tree error 0.261 m, limit 0.361: PASS
[demo] andreas  Submodel 2   GPS only     camera    5.534 m  1.180 deg   trees    5.514 m
[demo] andreas  Submodel 2   lower bound  camera    0.097 m  0.224 deg   trees      nan m
[demo] andreas  Submodel 2   ours         camera    0.419 m  0.549 deg   trees    0.456 m
[demo] andreas  Submodel 2   ours, median camera    0.304 m  0.538 deg   trees    0.456 m
[demo] andreas  Submodel 2   paper        camera    0.300 m  0.540 deg   trees    0.456 m
[demo] andreas Submodel 2: median tree error by stage [m]: colmap_init 5.514, initial aligned 1.224, loop aligned 0.641, batch aligned 0.456
[demo] andreas Submodel 2: camera translation RMSE 0.419 m, limit 0.400: FAIL
[demo] andreas Submodel 2: mean camera rotation error 0.549 deg, limit 0.690: PASS
[demo] andreas Submodel 2: median tree error 0.456 m, limit 0.556: PASS
[demo] all criteria: FAIL
[demo] working parts (all steps, tree errors): PASS
```

The exit code covers the working parts (all steps, tree errors); with `-e STRICT=1` it covers the camera errors too.

## How to reproduce

```bash
git clone -b osrr-replication https://github.com/OpenSourceRoboticsRepos/VIS4ROB-lab__bev_undercanopy_registration.git
cd VIS4ROB-lab__bev_undercanopy_registration
docker build -t bev-registration:demo .
python3 docker/fetch_data.py <data> andreas          # 627 MB; without a name: all three cases, 1.2 GB
docker run --rm -v <data>:/data:ro bev-registration:demo
# the apple farm (the 2222 BEV files come one by one from Google Drive, 36 minutes here)
python3 docker/fetch_data.py <data> seasons views
docker run --rm -v <data>:/data:ro bev-registration:demo seasons views
```

To keep all intermediate files, add `-u "$(id -u):$(id -g)" -e OUT_DIR=/out -v <empty dir>:/out`. No GPU and no display are needed. One
experiment took 15 to 23 minutes here with 2 CPUs.

## Limitations / notes

- The sparse models, the ground truth and the BEV images are the authors' files. COLMAP reconstruction and the BEV network were not run, so
  this checks the registration (Sections III-C and III-D of the paper) and not the whole chain.
- **Apple farm: is the difference in camera errors due to the BEVs?** Not confirmed. The ground-truth BEVs also cover only part of the images:
  196 of the 422 in the summer list and 106 of the 260 in the north list.
- **Translation error of Submodel 1:** the median (0.658 m) is still 0.06 m above the paper, while all other values of this experiment match
  to about 0.02 m. The reviewer note below gives a cause.
- **The final camera errors use fewer cameras than the earlier stages**, because `batch_cam_assign.py` gives some cameras to no batch: 406 of 419
  (Submodel 2), 307 of 364 (seasons), 126 of 137 (east) and 217 of 251 (north).
- In the east view the batch alignment lowers the tree error but raises the mean camera rotation error from 0.49 to 1.35 deg.
- The baselines (ICP, FGR, FICP, RICP, TEASER++) were not run: they need manually cut clouds.
- The case "no split Colmap" of Tables V and VI was not run: its model is not in the archive.
- Zenodo record 13900977 is an unpublished draft. The preview link of the README worked on 2026-12-24; if it is withdrawn, the default demo has no data.
- The Open3D messages about a missing display come from preview windows in `ICP_base_model.py`; they do not stop the pipeline.

## Reviewer note (2026-12-24)

For the pull request, the default case was downloaded again (627 MB) and the unchanged pipeline ran again, twice, on another computer. All tree
errors and all rotation errors are equal to the values above, but **the translation errors of the final cameras are not**:

| Translation error [m]: RMSE / median | Log above | New run 1 | New run 2 | All possible batch numbers (see below) | Paper |
| --- | --- | --- | --- | --- | --- |
| Submodel 1 | 0.860 / 0.658 | 0.857 / 0.658 | 0.841 / 0.597 | 0.838 to 0.985 / 0.597 to 0.658 | 0.60 |
| Submodel 2 | 0.419 / 0.304 | 0.419 / 0.304 | 0.618 / 0.380 | 0.419 to 0.618 / 0.298 to 0.380 | 0.30 |

- **Cause, part 1: the pose that is saved.** `batch_cam_assign.py` chooses a batch for each camera (`assigned_batch`), but saves `data["pose"]`, which is the pose
  from the first batch that contains the camera. In new run 1 this is another batch for 122 of 232 and 77 of 406 cameras. So the result depends on the
  numbers of the batches. The column "all possible batch numbers" was computed from the files of new run 1, for the 24 and 6 possible orders.
  With the pose of the chosen batch (a change of three lines, tested) the errors do not depend on the numbers, but they are not smaller: 0.985 / 0.658 m and 0.618 / 0.380 m.
- **Cause, part 2: the order of the files.** `Gr_Ex_heightslice.py` and `Gr_Ex_after_IICP.py` read the tree files with `glob`, whose order depends on the file system, and
  this order changes the numbers of the batches. With `sorted()` around the four calls, two runs on two different file systems gave equal errors (0.857 / 0.658 m and 0.419 / 0.304 m).
- **Translation only in the batch alignment.** `batch_alignment.py` compares the RMSE of a rigid transformation (mean over the points) with the RMSE of a pure
  translation (mean over the points and the three coordinates, so smaller by a factor of 1.73). The translation wins in all 7 batches; with the same formula
  the rigid transformation wins in all 7. Then the tree errors are 0.253 and 0.360 m, but the camera errors are larger (RMSE 0.983 and 0.596 m).
  The released version gives the tree errors of the paper.
- **The camera errors were computed again** with a separate script, from the camera poses that the pipeline writes. RMSE and mean rotation error
  are equal to the values in the files of `cam_error_evaluation.py`.
- **The reading as medians is supported by two more facts.** No numbering of the batches gives an RMSE near 0.60 or 0.30 m, while the medians include both values.
  And in Fig. 8 of the paper the heights of the red median lines, measured in the image of the page, are the values of Table III ("Batch aligned": 0.22 m and
  0.30 deg east, 0.26 m and 0.18 deg north) and of Section V-B ("LB": 0.08 m and 0.15 deg, 0.15 m and 0.19 deg).
- **Rotation error.** `calculate_rotation_error` measures the angle between the viewing axes of the two cameras, so a rotation about this axis is not
  counted. With the complete rotation the medians are 0.61 and 0.56 deg instead of 0.53 and 0.54 deg.
- **Data.** Zenodo record 13900977 has the state "unsubmitted"; without the link of the README it answers "not found". The listings of the
  three zip files and of the Google Drive folder show no predicted BEVs of the apple farm and no network weights.
- **Demo.** It now prints every criterion, with unchanged limits. Its exit code covers the working parts only, unless `STRICT=1` is set.
- The apple farm was not repeated.
