# Checkpoint 1: the data

{{COUNTRIES}} countries can print a receipt, for {{TOTAL}} country and year combinations. Every number comes from a named source. Nothing is estimated or filled in. The data tests pass.

**What I need from you:** a yes or no on each press item in section 4. They stay off the site until you say yes. Everything else is official and goes in now.

## 1. Launch countries

| Country | Why | Oldest birth year | Lines in 1975 / 1998 / 2010 |
|---|---|---:|---:|
{{LAUNCH}}

Mexico, Türkiye and Indonesia did not make the launch list because I found no official shop price history for them. They still get a baseline receipt with a Big Mac on it.

## 2. Coverage

- {{COUNTRIES}} countries get a receipt. {{Y1960}} of them go back to 1960 or earlier, and {{Y1980}} to 1980 or earlier.
- {{BIGMAC}} countries have a Big Mac line, and {{WFP}} have everyday food prices from the World Food Programme.
- Not included: Taiwan (the World Bank publishes nothing for it), Venezuela and Zimbabwe (the money was replaced too often to convert honestly), Somalia, North Korea, Cuba and a few very small territories (too little data).

## 3. Numbers to be careful with

- **India before 1984 is thin.** It has postage, world gold, the US dollar and GDP. Official petrol prices only start in 2002. I found no usable official LPG cylinder history, so LPG is not on the receipt.
- **India's food prices stop in 2023.** That is where the World Food Programme's data ends. The receipt prints the date.
- **UK "now" prices are from January 2025.** The statistics office's file ends there.
- **Nigeria is weak.** Official petrol prices start in 2015. Its 1998 receipt has only gold, the US dollar and GDP, and the official dollar rate jumped from ₦22 to ₦92 the next year, so the 1998 gold price at the official rate is probably much too low.
- **Lines marked † use an official exchange rate that was followed by a sharp devaluation.** The receipt will say so in small print.
- **I rejected some numbers.** The World Bank's dollar rate for Brazil before 1990 is 19% off its own GDP figures, so Brazil uses the central bank's rate. Three Big Mac entries for Türkiye and one for Poland are labelled in new money but written in old money, and I corrected the label. Canadian butter, beef, chicken and potatoes are left out because the old and new tables disagree by 16% to 50%.

## 4. Press items for you to approve or drop

| Item | Line | Years | Examples | Source |
|---|---|---|---|---|
{{PRESS}}

The owner decided on these. See `data/config/press_approved.json`.

## 5. Receipts for 1998

{{R1998}}

## 6. Receipts for 1975 and 2010

{{ROTHER}}

## 7. Licences

"Read" means I opened the terms page myself. Where it says no, the page was blocked or missing from here, and the licence is the one the publisher is known to use. Please check those before launch.

| Source | Tier | Licence or terms | Read |
|---|---|---|---|
{{LICENCES}}
