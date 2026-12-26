#!/usr/bin/env bash
# Usage inside WSL: bash run.sh check|smoke|stage1|confirm [plain]
# "plain" runs the same jobs with one docker container and no Nextflow.
set -euo pipefail
CODE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
STAGE="${1:-check}"
ENGINE="${2:-nextflow}"
DATA="${CARR_DATA:-/mnt/d/Research/STdeconv_benchmark/data/groundtruth/rarecell_52scenario_suite}"
OUT="${CARR_OUT:-/mnt/d/Research/carr_v3_runs}/$STAGE"
IMAGE="carr/tangram-gpu:v1"
NEXTFLOW="${NEXTFLOW:-$HOME/nextflow}"

if [ "$STAGE" = check ]; then
    bad=0
    docker image inspect "$IMAGE" --format 'image ok: {{.Id}}' || { echo "MISSING image $IMAGE"; bad=1; }
    for base in B08_confusable_bg3 B02_stable_bg5 B06_medium_ref70 B09_confusable_bg5 B12_lowref_ref70; do
        for f in sc_reference_counts.csv sc_reference_labels.csv pseudo_spot_expression_depth_100.csv \
                 pseudo_spot_expression_depth_025.csv pseudo_spot_ground_truth.csv build_config_and_audit.json; do
            [ -f "$DATA/$base/$f" ] || { echo "MISSING $DATA/$base/$f"; bad=1; }
        done
    done
    NXF_VER=24.10.9 "$NEXTFLOW" -version | grep -i version || { echo "MISSING Nextflow"; bad=1; }
    [ "$bad" = 0 ] || { echo "CHECK FAILED"; exit 1; }
    docker run --rm --gpus all -v "$CODE":/code:ro "$IMAGE" \
        python -c "import torch; print('GPU:', torch.cuda.get_device_name(0))"
    docker run --rm -e PYTHONDONTWRITEBYTECODE=1 -v "$CODE":/code:ro "$IMAGE" python /code/tests/run_tests.py
    echo "CHECK PASSED"
    exit 0
fi

mkdir -p "$OUT"
cd "$OUT"
if [ "$ENGINE" = plain ]; then
    docker run --rm --gpus all -e PYTHONDONTWRITEBYTECODE=1 \
        -v "$CODE":/code:ro -v "$DATA":/data:ro -v "$OUT":/out "$IMAGE" \
        python /code/bin/run_grid.py --stage "$STAGE" --data-root /data --out-dir /out --device cuda
else
    STAMP="$(date +%Y%m%d_%H%M%S)"
    mkdir -p reports
    NXF_VER=24.10.9 "$NEXTFLOW" run "$CODE/main.nf" -resume \
        --stage "$STAGE" --data_root "$DATA" --outdir "$OUT" \
        -with-trace "reports/trace_$STAMP.tsv" -with-report "reports/report_$STAMP.html" \
        -with-timeline "reports/timeline_$STAMP.html"
    cat "$OUT/summary/summary.txt"
fi
echo "FINISHED: $OUT/summary"
