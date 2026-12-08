---
name: project-phase1-s3-one-cell-of-error
description: "2026-12-07: step 7's geocoding half, started from the impact side -- a 98 m address error gives the wrong yes/no to the opening 20-minute grocery walk question for 5.5% of structures, 16.4% at a 10-minute limit, and 0.02% for driving"
metadata:
  type: project
---

# What one cell of error costs

**2026-12-07.** Step 7 is "grocery and geocoding truth audit". The grocery half has taken weeks.
The geocoding half had never been started, and was filed as "whether a household's address
resolves to the right cell. Not started."

The instinct is to start by testing a geocoder. That is the wrong end. There is no address box in
this product yet, and before building one the question with a product consequence is **how much
does being one cell out change what we tell somebody** -- because that is the accuracy budget the
resolver has to fit inside, and it is answerable today, offline, with no geocoder and no network.
This is the project's own prevalence-and-impact order: measure the impact of an error before
building the thing that makes it.

`scripts/measure_what_one_cell_of_error_costs.py`,
`docs/experiments/s3-19-what-one-cell-of-error-costs.json`.

## What was measured, and on what

The **published bytes**, `spikes/g3-render/fixtures/published/*.bin` -- not the source raster. A
household sees the published plane: whole minutes, `uint8`, reprojected to a lon/lat grid with
NEAREST. Measuring the source grid would answer a question nobody is asked.

One published cell is **97.5 m north-south, 98.1 m east-west, 138.3 m on the diagonal.**

Two error models, reported separately, because one of them describes the map and the other
describes a household:

* **Any direction wrong** -- the cell has at least one neighbour that would change the answer.
  This is an upper bound and it reads like a probability if quoted alone.
* **A random direction wrong** -- the share of a cell's directions that change the answer, which
  is the chance for an address that lands one cell out in a direction nobody chose.

And a third thing kept apart from both: a neighbour with **no published minute at all**. One cell
of error there turns a number into no answer, which is a less harmful failure and a more visible
one, because the page shades it and says so.

## The opening layer, `own_triangle_grocery_walk`

258,048 cells carry a minute, holding 510,193 structures.

| | cells | structures |
|---|---:|---:|
| one cell moves the figure by more than 5 minutes | 72,537 (28.1%) | 21.0% |
| at the opening **20-minute** limit, ANY direction flips the answer | 23.3% | 18.7% |
| at 20 minutes, a **random** direction flips it | **6.99%** | **5.49%** |
| at **10 minutes**, a random direction flips it | 16.62% | **16.44%** |
| at 30 minutes, a random direction flips it | 3.80% | 2.35% |
| has a neighbour that cannot say | 35,507 | 0.87% |

The move itself, in published minutes: **average per direction** median 1.6, mean 2.2, p90 4,
p99 11.1, max 63. **Worst of eight directions** median 4, mean 5.4, p90 11, p99 31, **max 112**.

So the plain statement: **a 98 m address error gives a household the wrong answer to their own
question about one time in eighteen at the 20-minute limit the page opens on, and about one time
in six at a 10-minute limit.** Not a wrong number -- the wrong yes or no.

## The budget, as a curve rather than a number

A resolver's error is not always one cell. A rooftop geocode is metres, a street-interpolated one
is tens to a few hundred, a postcode centroid is kilometres -- which on this grid is one cell, two
or three, and ten. So the figure is measured over the **ring** at each distance: every cell exactly
that far out, which is the set of places an error of that size can put you.

Chance that an error of that size, in a direction nobody chose, gives the household the **wrong
yes or no**, weighted by structures, on `own_triangle_grocery_walk`:

| error | about | at 10 min | at 20 min | at 30 min |
|---|---|---:|---:|---:|
| 1 cell | 98 m | 16.4% | **5.5%** | 2.4% |
| 2 cells | 196 m | 26.6% | 9.2% | 4.0% |
| 3 cells | 294 m | 35.4% | 12.5% | 5.4% |
| 5 cells | 490 m | 49.6% | 17.9% | 7.9% |
| 10 cells | 980 m | **69.2%** | 28.4% | 13.5% |

A postcode-centroid resolver, about a kilometre out, answers a 10-minute walking question wrongly
**more often than it answers it rightly**. The same error on the drive layer at 20 minutes is
0.06%.

**The ten-cell row found a defect in the measurement itself.** The neighbour shift computed its
source window and its destination window separately, and for an offset at least as wide as the
plane the two disagreed in size: `could not broadcast input array from shape (1,2) into shape
(0,0)`. It raised rather than returning a wrong number, so nothing measured before it was affected
-- but the one-cell measurement had been committed before the curve was added, and the crash was
found by the suite, not by me. The destination window is now derived from the source window by
subtracting the offset, which cannot disagree with it, and
`test_a_ring_wider_than_the_plane_has_no_cells_rather_than_crashing` holds it there.

## Walking and driving are not the same product

`own_triangle_grocery_drive`, at 20 minutes: a random one-cell error flips the answer for **0.06%
of cells and 0.02% of structures**, and the figure moves by more than 5 minutes in 0.1% of
structures. Three orders of magnitude apart from the walk layer.

That is not a surprise once stated -- driving times vary smoothly over 100 m while walking times
can jump by a long detour when the two cells are on opposite sides of a road nobody can cross --
but it changes what an address box has to do. **It is the tight walking thresholds that need a
rooftop-accurate resolver.** A street-interpolated geocode, routinely tens of metres out and
sometimes much worse, is adequate for a drive layer at 20 minutes and not adequate for a walk
layer at 10.

`own_triangle_park_walk` behaves like the grocery walk: 13.90% of structures at 10 minutes, 4.86%
at 20. `own_triangle_specialty_grocery_walk` is the most sensitive of all at 20 minutes, because
its qualifying area is small and almost all of it is edge.

## Cells are not households, and the first version of this measurement forgot it

The cell figures and the structure figures differ by enough to change what the measurement means,
and the structure figures are the ones about people.
`own_triangle_buildings_per_cell.npy` -- 512,633 footprints over 134,477 source cells -- is the
nearest thing on disk to a population, reprojected onto the published grid with the exporter's own
function rather than a second copy of it.

**Two defects in my own first run, both caught by looking at the output rather than by reasoning
about it.**

1. **The denominators did not match.** The cell share was "of cells inside the limit" and the
   structure share was "of all structures anywhere", so the two sat side by side looking
   comparable while answering different questions -- and the structure figure looked reassuring
   because its denominator was four times too big. At 20 minutes it read 8.9% where the matched
   figure is 18.7%. `weighted()` now takes the denominator mask explicitly and **refuses** a
   numerator that is not inside it.
2. **The worst of eight directions was the only figure.** A household lands in one direction, not
   in the worst of eight. Quoting 23.3% as the chance of a wrong answer overstates it by a factor
   of three; the random-direction figure is 6.99%.

The weights are a proxy and the record says so: footprints include sheds and warehouses, so a
distribution centre weighs like a neighbourhood. NEAREST resampling does not conserve a count
either -- 512,633 structures on the source grid become 523,987 on the published one, +2.2% -- and
both totals are in the record rather than averaged away.

## What this does not establish

* **Nothing about any geocoder.** No address was resolved. This is the cost of being one cell out,
  whatever puts you there.
* **Nothing about whether the minutes are right.** Two neighbouring cells can agree and both be
  wrong. This measures how much the answer depends on *which* cell you are in.
* **Nothing about where households actually are.** Structures are a proxy for that and a crude
  one.

## And then the other half: what a real geocoder costs

The curve says what an error of a given size costs. What was missing was how far out a real
resolver is -- and that was measured on **2026-11-03** and has been sitting in
`v2/data/geocode_bench.json` ever since: 40 OSM address points through the US Census geocoder and
public Nominatim, with the distance from each answer to the truth.

`scripts/measure_what_a_geocoder_costs.py` puts the two together by sampling rather than by
arithmetic. Draw a cell weighted by structures from the cells that publish a minute; draw a uniform
position **inside** it, because a household is somewhere in the cell and the centre is the furthest
point from every boundary; draw an error distance from the provider's own distribution and a
uniform direction; then compare the published verdict at the cell that lands in with the verdict at
the cell the household is really in.

Chance a household is given the **wrong yes or no** on `own_triangle_grocery_walk`, over all
sampled households that have a published minute, weighted by structures:

| provider | matched | median error | at 10 min | at 20 min | at 30 min |
|---|---|---|---:|---:|---:|
| US Census | 33 of 40 | 81 m | 5.07% | **4.93%** | 2.98% |
| Nominatim | 36 of 40 | 0 m | 1.19% | 1.15% | 0.70% |
| a perfect geocoder | -- | 0 m | -- | **0.00%** | -- |

**About one household in twenty is told the wrong thing by the Census geocoder at the threshold the
page opens on.** Another 0.5% are told nothing at all where there was an answer, and 0.13% land
outside the published area entirely. The last row is the control: a resolver that is never wrong
must cost nothing, and it measures zero.

**Nominatim's figure is not a fair comparison and the bench says so in its own first line.** The
truth set is the OSM address point each query was built from, and Nominatim IS built on OSM, so its
median error of 0 m is partly a statement about the truth rather than about the geocoder. The
Census number is the one to plan against.

**What this does not establish**, and it is a lot: nothing about what households actually type. The
40 queries were generated from OSM points, so there is no misspelling, no apartment number, no new
subdivision, no rural route. And the match RATE is reported but not modelled -- **Census failed to
resolve 7 of 40 addresses**, 17.5%, which is a bigger problem than the 5% it gets wrong, and a
different one: the household gets no answer rather than a false one.

## Two things it feeds

**The address box that does not exist yet** now has a budget: for walk layers at tight thresholds
it needs rooftop accuracy, and the page probably needs to show a neighbourhood rather than one
cell's verdict. A single cell's yes/no, presented as the household's answer, is confident to a
precision the grid does not have.

**S3.1, the matched 100 m / 200 m grid comparison** -- "the decision S3 exists to make". This is
the first measurement of how much the published answer depends on the cell you are in, taken on
the 100 m grid. The same script run against a 200 m export is the other half of that decision, and
it has not been run.

Suite 2,275 passed / 0 failed / 0 errors / 24 skipped, of 2,299 collected, by
`scripts/suite_counts.py`. An earlier draft of this line said 2,254 of 2,278, which I had typed
from an estimate before running the counter -- the third time this project has caught a
hand-written suite figure, and the reason the counter exists.

Records: `docs/experiments/s3-19-what-one-cell-of-error-costs.json` and
`docs/experiments/s3-20-what-a-geocoder-costs.json`.
