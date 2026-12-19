# Focus stacking

**Module and simulation.** Physical camera operation is blocked. No body key assignment or first-start procedure is proposed. The separate desktop operation works on copies.

Combine sharp parts of a stationary subject at several focus distances. The simulated camera sequence and the desktop merge can be exercised separately.

## Controls and defaults

`PROGRAM 4` uses Live View and focus drive. `STEPS` 1–10, default 1 relative unit. `NEAR` 0 farther (default) or 1 nearer. `STACK_N` 2–40 frames, default 5. `SETTLE` 50–3000 ms in 50 ms steps, default 300.

## Try it

Open [Ubuntu on Windows](../windows.md) or a Linux terminal. From the [built project folder](../building.md), follow the [lab launch steps](../README.md) to start a fresh simulator session.

**T7 lab · same window · after the line beginning `T7 lab`**

Enter these commands in the simulator. The last line returns you to Bash.

```lab
set PROGRAM 4
set STACK_N 2
set NEAR 1
set STEPS 3
run
tick 1
tick 300
quit
```

**Bash · project folder · `.venv` active · after `quit`**

If `build/samples` is missing, run `python3 -m companion examples build/samples` here once to create the [sample inputs](../companion.md). Use a fresh destination each time.

```bash
python3 -m companion focus build/samples/focus-*.png -o build/stack-example.tif
```

Expect two shots in one group, relative positions 0 then −3 and a single restore. The desktop example uses generated photos from two planes.

## How it works

Expose the initial position, step once when ready, wait for the settling deadline and repeat. A driver failure cancels further moves. On desktop, align to the first frame. A smoothed absolute Laplacian weights locally sharp pixels cubically. Inputs stay separate. `group focus` saves an ordered list for later processing.

At least (frames − 1) × settle time plus releases and movement. Desktop O(frames × pixels) fusion plus registration. Two 24 MP synthetic planes took 4.14 s and about 2 GiB peak here.

## Evidence and limitations

Direction, delays, missing drive, cancellation and failed movement restored the simulated position. Two complementary planes reduced central linear-RGB RMSE from 0.038242 to 0.003021. A separate 24 MP pair aligned within three pixels.

A real lens can stall or fail to return exactly. There is no qualified lens or card group binding. Focus breathing, camera rotation, noise and moving subjects can cause seams. Use the sharpest useful starting frame.

### Turn it off

Use `cancel` then `set PROGRAM 0`. A desktop merge is optional. Keep the original group.

## Source

- [core/sequence.c](../../core/sequence.c)
- [companion/merge.py](../../companion/merge.py)
- [tests/contracts.c](../../tests/contracts.c)
- [tests/test_merge.py](../../tests/test_merge.py)
- [tools/bench_photos.py](../../tools/bench_photos.py)

[Guide index](../README.md) · [Test results](../testing.md) · [Readiness](../status.md)
