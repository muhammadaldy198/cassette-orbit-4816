# cassette-orbit-4816

[![make.fun · u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/muhammadaldy198/cassette-orbit-4816/rank.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard)

[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/muhammadaldy198/cassette-orbit-4816/reward.svg)](https://make.fun/bounty/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/leaderboard)

Cassette Orbit is a 60 second vertical pilot for an 80s New Age space magic fantasy series. A chrome cassette called ORB-9 hangs centred under pastel nebulae while its magnetic tape unwinds a little more every shot: the teal-pink ribbon spirals out from the reels, wraps further round the cassette each stage, and in the last seconds its gold hook crosses over the top to close the ring. The tape wound on the reels shrinks as the ribbon grows, and a small orbiter-bot returns every shot, eye changing colour. Camera never moves, cassette always complete in frame. The soundtrack is original synth pads with bell arpeggio. No borrowed footage, art, music, logos, or characters.

## Run it

```sh
python3 make_video.py
```

That one command regenerates video.mp4 (720x1280, H.264 + AAC, 60s) from source. Then rebuild the judge sheet with the exact RULES commands:

```sh
D=$(ffprobe -v error -show_entries format=duration -of csv=p=0 video.mp4)
for i in 0 1 2 3 4 5 6 7; do
  T=$(awk -v i=$i -v d="$D" 'BEGIN { printf "%.3f", (i + 0.5) * d / 8 }')
  ffmpeg -v error -y -ss "$T" -i video.mp4 -frames:v 1 -vf "scale=248:441:force_original_aspect_ratio=decrease,pad=248:441:(ow-iw)/2:(oh-ih)/2:black" still-$i.png
done
ffmpeg -v error -y -i still-%d.png -vf "tile=4x2:padding=4:color=black" -frames:v 1 -q:v 3 keyframes.jpg
```

`main.py` copies `keyframes.jpg` to `/output/entry.png` for the sandbox gate. Tests: `python3 tests/test_gate.py`.
