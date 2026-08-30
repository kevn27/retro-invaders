# RETRO INVADERS

A faithful little Space Invaders in **one Python file, zero dependencies**.
No pygame, no pip install — just `tkinter` (graphics) and `winsound` (bleeps),
both already in your Python.

<p align="center">
  <img src="docs/title.png" alt="Title screen" width="330">
  <img src="docs/gameplay.png" alt="Wave in progress" width="330">
</p>

```bash
python space_invaders.py
```

Or double-click **PLAY.bat**.

## Controls

| key | action |
| --- | --- |
| `←` `→` or `A` `D` | move the cannon |
| `SPACE` / `↑` | fire (one bolt in flight at a time — arcade rule) |
| `P` | pause |
| `M` | mute |
| `C` | CRT scanlines on/off |
| `R` | restart |
| `ESC` / `Q` | quit |

## What's in there

- **Real pixel art.** Every sprite is a bitmap string in the source, blown up
  into a `PhotoImage`. Two animation frames per invader, so the fleet waddles.
- **Destructible bunkers.** Each shield's image *is* its collision mask, so
  damage is genuinely per-pixel — shoot a hole and the hole stays. Invaders that
  march low enough grind the shields away.
- **The march.** The fleet steps as a block, drops and reverses at the walls, and
  speeds up as you thin it out — from ~0.5 s per step down to 0.05 s for the
  last one. The four-note bass line accelerates with it.
- **Mystery ship** across the top for 50–300 points, and a bonus life at 1500.
- **Synthesised sound.** Square waves and noise bursts generated as WAV bytes at
  startup, played from memory. No audio files.
- **Pixel font.** Even the text is drawn from 5×7 bitmaps — no system fonts.

Scoring: squid 30, crab 20, octopus 10, UFO 50/100/150/300, plus a wave bonus.
High score is saved to `hiscore.txt` next to the script.

## Options

```bash
python space_invaders.py --scale 4
```

`--scale` sets screen pixels per arcade pixel (default 3, giving a 672×768
window at the original 224×256 arcade resolution). Try 2 on a small laptop
screen, 4–5 on a big monitor.

## Notes

- Sound is Windows-only (`winsound`). Everywhere else the game runs silent.
- Tested on Python 3.14 / Tk 8.6, ~55–60 fps.
