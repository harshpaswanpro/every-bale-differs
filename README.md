# Every bale differs

> **When should a straw cook stop, if no two bales are the same?** One fixed time gets 42% of loads in grade. A quick test and one sample get 93%.

Crop residue such as rice straw or bagasse can be cooked to split it into fibre, xylan and lignin. Stop too soon and lignin stays in the fibre. Cook too long and the xylan spoils. Wet or ash-rich bales cook slower, so one recipe cannot suit them all. This project compares four ways to choose the cooking time, and lets you stop the cook yourself.

**[Open the plant](https://harshpaswanpro.github.io/every-bale-differs/)**

![A bright pilot hall beside straw fields: a glass vessel full of dark liquor and pale fibres, with a timer dial and a stop button.](assets/cook.jpg)

You cook five bales. Push a probe into the straw, start the vessel, watch the liquor turn dark, send one sample to the lab, and press stop. Then see what came out on the dish.

![The bench with the first forty loads: pale fibre is in grade, brown was stopped too soon, grey too late.](assets/bench.jpg)

## What it found

400 simulated loads of bagasse, rice straw and wheat straw. A load is in grade when its fibre ends with 4 to 6% lignin:

| How the cooking time is chosen | In grade | Too short | Too long |
|---|---|---|---|
| One time for every load | 42% | 30% | 29% |
| One time per crop | 46% | 28% | 26% |
| Quick test before the cook | 65% | 16% | 20% |
| Quick test, then a sample during the cook | 93% | 2% | 5% |

- **Knowing the crop is not enough.** Two bales of the same straw can differ more than two crops do.
- **A sample taken during the cook helps most**, because it shows how fast that load is really cooking. The average cook takes about as long as before.
- **Timing matters.** A sample taken 20 minutes after full heat gives 45% in grade, which is worse than using only the quick test. The best moment here is 60 to 70 minutes.
- **So does the lab.** If the lab error doubles from 5% to 10%, loads in grade fall from 93% to 71%.

![Loads in grade, by the minute at which the sample is taken](assets/sample.png)

## How it works

- `src/cook/model.py` lets lignin, xylan and cellulose leave the fibre with first-order kinetics. Speeds follow the Arrhenius equation and differ from load to load. Dissolved xylan slowly spoils.
- The quick test reads moisture, ash and lignin with some error. A linear regression, trained on 150 earlier loads, turns the readings into a speed and then into a cooking time.
- The sample gives the lignin in the fibre part-way through. The model works out which speed explains it, combines that with the quick test and corrects the time.
- `web/` runs the same model in the browser, in a 3D pilot hall made in code with three.js (`lab.js`). A test checks that it matches Python.

```
pip install -e ".[dev]"
python -m cook         # writes reports/, assets/sample.png and web/data.json
pytest -q
npm install && npm run build
```

## Limits

All loads, speeds and test errors are simulated from ordinary textbook ranges (`config.yml`). I had no company data. This is a general cook, not any company's process, so the numbers compare ways to choose a time and nothing more.

The model has one vessel at 140 °C with perfect mixing. It leaves out silica, chemical recovery, and the washing and upgrading steps after the cook. Sampling a hot vessel also needs safe equipment, which is not costed here.

A practice project by Harsh Paswan. Not connected to any company.

**[See all my projects](https://harshpaswanpro.github.io/)** in one room.
