#!/usr/bin/env python3
"""Run the authors' command_*.py scripts and compare them with the paper.

    run_demo.py [andreas] [seasons] [views]

The authors' scripts run unchanged. This wrapper only
  * lays the data out under the paths written in those scripts;
  * replaces step 1 (reading GPS and gimbal data from the photographs) by the
    result shipped by the authors, Images_LV95_batches.csv;
  * watches the exit code of every step, which the scripts ignore.

Every criterion is printed as PASS or FAIL. The exit code covers the working
parts: every step ends without an error and the tree errors are within their
limits. With STRICT=1 it covers the camera errors too.

Environment: DATA_DIR (default /data), OUT_DIR (default: a temporary folder),
STRICT (default 0).
"""
import csv
import json
import os
import re
import runpy
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("DATA_DIR", "/data")).resolve()
# command_perpendicular_views.py uses absolute paths under this folder.
AUTHOR_HOME = Path("/home/zjw/SP")

WINTER_GT = "applefarm-230209_merge_v9_calibrated_external_camera_parameters.txt"
SUMMER_GT = "apple-farm-20230627-north_calibrated_external_camera_parameters.txt"
EAST_GT = "apple-farm-230209-east_calibrated_external_camera_parameters.txt"
KASTELHOF_OFFSET = (2678199.0, 1258409.0, 445.0)
ANDREAS_OFFSET = (2684399.0, 1251969.0, 200.0)

# Camera translation RMSE [m], mean camera rotation error [deg], median 3D tree
# centre error [m]: column "Ours" of Tables I to VI, one row per query model.
CASES = {
    "andreas": {
        "script": "command_andreas.py",
        "config": "config_andreas.json",
        "project": "Case_Opposite_View_andreas/Project_andreas",
        "shipped_offset": ANDREAS_OFFSET,
        "paper": {1: ("Submodel 1", 0.60, 0.53, 0.261), 2: ("Submodel 2", 0.30, 0.54, 0.456)},
    },
    "seasons": {
        "script": "command_diffseasons.py",
        "config": "config_diffseasons.json",
        "project": "Case_Different_Seasons/Project_seasons",
        "shipped_offset": KASTELHOF_OFFSET,
        "paper": {1: ("Summer", 0.44, 0.74, 0.284)},
    },
    "views": {
        "script": "command_perpendicular_views.py",
        "config": "config_perpendicular_views.json",
        "project": "Case_Perpendicular_View/Project_diffviews",
        # The shipped file was written with the offset of the other site.
        "shipped_offset": ANDREAS_OFFSET,
        "paper": {1: ("Summer east", 0.22, 0.30, 0.118), 2: ("Summer north", 0.26, 0.18, 0.196)},
    },
}
# Allowed excess over the paper, fixed before the first run.
MARGINS = (0.10, 0.15, 0.10)
CRITERIA = (("camera translation RMSE", "m"), ("mean camera rotation error", "deg"), ("median tree error", "m"))


def link(source, target):
    if not source.exists():
        raise FileNotFoundError(f"{source} is missing: run docker/fetch_data.py first")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.symlink_to(source)


def prepare(name, case, work):
    """Create the folder layout that the authors' script expects."""
    project = work / "Dataset" / case["project"]
    link(ROOT / "Apple-Farm", work / "Apple-Farm")
    for model in sorted((DATA / case["project"] / "Models").glob("Model_*")):
        # A copy: the pipeline writes next to the sparse model.
        shutil.copytree(model / "sparse", project / "Models" / model.name / "sparse", copy_function=shutil.copyfile)

    bev = DATA / "BEV_Kastelhof"
    if name == "andreas":
        link(DATA / "Case_Opposite_View_andreas/Data_andreas", work / "Dataset/Case_Opposite_View_andreas/Data_andreas")
    elif name == "seasons":
        source = DATA / "Case_Different_Seasons/Data_diff_seasons"
        shutil.copyfile(DATA / case["project"] / "trans.txt", project / "trans.txt")
        link(source / "image_list_winter.txt", work / "case2/winter/image_list_winter.txt")
        link(source / WINTER_GT, work / "case2/winter" / WINTER_GT)
        link(bev / "BEV_Kastelhof_Winter_gt", work / "case2/winter/BEV_Kastelhof_Winter_gt")
        link(source / "image_list_summer.txt", work / "case2/summer/image_list_summer.txt")
        link(source / SUMMER_GT, work / "case2/summer" / SUMMER_GT)
        # The predicted BEVs are not released. This is the alternative that the
        # authors left as a comment in command_diffseasons.py.
        link(bev / "BEV_Kastelhof_Summer_north_gt", work / "case2/summer/bev_dynamic_kastelhof_summer")
    else:
        source = DATA / "Case_Perpendicular_View/Data_diffviews"
        target = work / "Dataset/Case_Perpendicular_View/Data_diffviews"
        # This archive has no image_list_winter.txt; the base model has the same list.
        link(DATA / case["project"] / "Models/Model_0/image_list_path.txt", target / "winter/image_list_winter.txt")
        link(source / WINTER_GT, target / "winter" / WINTER_GT)
        link(bev / "BEV_Kastelhof_Winter_gt", target / "winter/BEV_Kastelhof_Winter_gt")
        link(source / "image_list_east.txt", target / "summer_east/image_list_east.txt")
        link(source / EAST_GT, target / "summer_east" / EAST_GT)
        link(source / "image_list_north.txt", target / "summer_north/image_list_north.txt")
        link(source / SUMMER_GT, target / "summer_north" / SUMMER_GT)
        # One folder for both query models, as in the authors' script; the
        # predicted BEVs are not released, so it holds the ground-truth ones.
        for folder in ("BEV_Kastelhof_Summer_east_gt", "BEV_Kastelhof_Summer_north_gt"):
            for image in sorted((bev / folder).glob("*.png")):
                merged = work / "case2/summer/bev_dynamic_kastelhof_summer" / image.name
                if not merged.exists():
                    link(image, merged)
        # In the image, AUTHOR_HOME points to a path in /tmp that is free to use.
        Path(os.readlink(AUTHOR_HOME)).symlink_to(work)
    return project


def write_step1_result(case, project):
    """Write Images_LV95_batches.csv for the offset of the configuration."""
    config = json.loads((ROOT / "Apple-Farm/config" / case["config"]).read_text())
    shift = [a - b for a, b in zip(case["shipped_offset"], config["offset"])]
    with (DATA / case["project"] / "Images_LV95_batches.csv").open(newline="") as src:
        rows = list(csv.reader(src))
    for row in rows[1:]:
        row[:3] = [repr(float(value) + delta) for value, delta in zip(row[:3], shift)]
    with (project / "Images_LV95_batches.csv").open("w", newline="") as dst:
        csv.writer(dst).writerows(rows)


def run_pipeline(case, work, project):
    """Run the authors' script; return the list of steps that failed."""
    failed = []
    real_call = subprocess.call

    def watched_call(command, *args, **kwargs):
        step = Path(command[1]).name
        if step == "collect_transform_image_data.py":
            write_step1_result(case, project)
            return 0
        start = time.monotonic()
        code = real_call(command, *args, **kwargs)
        print(f"[demo] {step} {' '.join(command[3:5])[:40]}: exit {code}, {time.monotonic() - start:.0f} s")
        if code:
            failed.append(step)
        return code

    subprocess.call = watched_call
    try:
        os.chdir(work)
        runpy.run_path(str(work / "Apple-Farm" / case["script"]), run_name="__main__")
    finally:
        subprocess.call = real_call
        os.chdir(ROOT)
    return failed


def read_metrics(project, model):
    """Read the numbers written by the authors' evaluation scripts, per stage."""
    evaluation = project / "Correctness_loop/evaluation"
    cameras = evaluation / "Camera_poses_compare/Cam_pose_Error"
    trees = {}
    with (evaluation / f"Tree_centers_eval/Ours/Eval/errors_stats_m{model}.csv").open(newline="") as file:
        for row in csv.DictReader(file):
            trees[row["idx"]] = float(re.sub(r"[{}]|np\.float64|[()]", "", row["Median_XYZ_Dist"]))
    result = {}
    for stage, camera_file, tree_key in (
        ("GPS only", "colmapinit_cam_errors", "colmap_init"),
        ("final", "batchalign_cam_errors", "batch aligned"),
    ):
        errors = json.loads((cameras / f"{camera_file}_m{model}_gt.txt").read_text())
        result[stage] = (errors["RMSE_t"], errors["MRE_r"], trees[tree_key])
    # Not part of the pass criterion: medians of the same per-camera errors.
    medians = [
        statistics.median(float(line) for line in (cameras / f"Figures/batch_boxplot_m{model}_{kind}.txt").open())
        for kind in "tr"
    ]
    result["median"] = (*medians, trees["batch aligned"])
    bound = json.loads((cameras / f"gt_errors{model}.txt").read_text())
    result["lower bound"] = (bound["RMSE_t"], bound["MRE_r"], float("nan"))
    result["tree stages"] = trees
    return result


def run_case(name, out):
    """Run one experiment; return (working parts are good, all criteria are met)."""
    case = CASES[name]
    work = out / name
    work.mkdir(parents=True)
    print(f"[demo] === {name}: {case['script']} ===")
    project = prepare(name, case, work)
    failed = run_pipeline(case, work, project)
    works = strict = not failed
    print(f"[demo] {name}: steps without an error: {'FAIL (' + ', '.join(failed) + ')' if failed else 'PASS'}")
    for model, (label, *paper) in case["paper"].items():
        try:
            metrics = read_metrics(project, model)
        except (OSError, KeyError, ValueError) as err:
            print(f"[demo] {name} {label}: no result ({err})")
            works = strict = False
            continue
        for title, values in (
            ("GPS only", metrics["GPS only"]),
            ("lower bound", metrics["lower bound"]),
            ("ours", metrics["final"]),
            ("ours, median", metrics["median"]),
            ("paper", paper),
        ):
            print(
                f"[demo] {name:8s} {label:12s} {title:12s} camera {values[0]:8.3f} m {values[1]:6.3f} deg"
                f"   trees {values[2]:8.3f} m"
            )
        stages = ", ".join(f"{key} {value:.3f}" for key, value in metrics["tree stages"].items())
        print(f"[demo] {name} {label}: median tree error by stage [m]: {stages}")
        for (what, unit), ours, ref, margin in zip(CRITERIA, metrics["final"], paper, MARGINS):
            good = ours <= ref + margin
            strict = strict and good
            works = works and (good or what != "median tree error")
            print(f"[demo] {name} {label}: {what} {ours:.3f} {unit}, limit {ref + margin:.3f}: {'PASS' if good else 'FAIL'}")
    return works, strict


def main():
    names = sys.argv[1:] or ["andreas"]
    unknown = [name for name in names if name not in CASES]
    if unknown:
        sys.exit(f"unknown case {unknown}; choose from {list(CASES)}")
    sys.stdout.reconfigure(line_buffering=True)
    with tempfile.TemporaryDirectory() as scratch:
        out = Path(os.environ.get("OUT_DIR", scratch))
        results = {name: run_case(name, out) for name in names}
    works = all(result[0] for result in results.values())
    strict = all(result[1] for result in results.values())
    print(f"[demo] all criteria: {'PASS' if strict else 'FAIL'}")
    print(f"[demo] working parts (all steps, tree errors): {'PASS' if works else 'FAIL'}")
    sys.exit(0 if (strict if os.environ.get("STRICT") == "1" else works) else 1)


if __name__ == "__main__":
    main()
