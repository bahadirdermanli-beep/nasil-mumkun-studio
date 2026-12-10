#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p media
for id in 32395002 5237590 36253199 32394996 2723332 29900533 35576270 6739601 7057342 40577171 5538723 37262122 33008536; do
  curl --fail --silent --show-error --location --max-time 120 --retry 3 \
    "https://www.pexels.com/download/video/${id}/" -o "media/${id}.mp4"
  ffprobe -v error "media/${id}.mp4"
done
curl -fsSL --retry 3 https://upload.wikimedia.org/wikipedia/commons/b/b6/N987AK%27s_black_box.jpg -o media/ntsb.jpg
curl -fsSL --retry 3 https://upload.wikimedia.org/wikipedia/commons/0/0f/Flight_Recorders.jpg -o media/flight-recorders.jpg
curl -fsSL --retry 3 https://oceanexplorer.noaa.gov/wp-content/uploads/2018/09/d2-1280x720-2.mp4 -o media/noaa-d2.mp4
curl -fsSL --retry 3 https://oceanexplorer.noaa.gov/wp-content/uploads/2022/02/loading-rovs-1280x720-1.mp4 -o media/noaa-deck.mp4
