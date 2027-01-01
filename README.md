# Birth-Year Receipt

A static website that prints a shop receipt: what things cost the year you were born, and what they cost now, in your country's money.

198 countries, 10,138 receipts. No server, no cookies, no accounts.

## Run it

You need Node 22.18 or newer.

```bash
npm install
```

```bash
npm run build
```

```bash
npm run preview
```

The preview runs at http://localhost:4173. A full build takes about two minutes. To work on the design, build a few countries:

```bash
npm run build -- --only in,us,ng
```

`npm test` checks the data, every receipt's wording, and the layout of every picture. `npm run check` checks the types.

## Put it online

GitHub builds the site and puts it on GitHub Pages every time you push to `main` (see `.github/workflows/pages.yml`). Nothing is uploaded if a test fails.

To set it up once:

1. Push this folder to a GitHub repository called `birth-year-receipt`. On GitHub's free plan it has to be public.
2. In the repository, open Settings > Pages and set Source to GitHub Actions.
3. Check the address in `site.config.json`. It must match the real one, including the part after the domain: `"url": "https://your-name.github.io/birth-year-receipt"`. Every link, link preview and picture uses it. Without an address the build still works for a preview, but it leaves the link-preview tags out and warns you not to put it online.

To use your own domain, add it under Settings > Pages > Custom domain, then change `url` to match and push.

**Limits.** GitHub Pages allows 1 GB per site and about 100 GB of traffic a month. A full build is 428 MB, and each new year adds about 8 MB. If a receipt goes viral, traffic is the limit you would meet first.

**Another host.** `dist` is a plain static site, so any host that serves `page.html` at `/page` works. Cloudflare Pages also reads the security headers in `dist/_headers`, which GitHub Pages ignores. Its Free plan takes 20,000 files per site. A full build now makes 20,488, so the whole site no longer fits the Free plan there. Set `"maxFiles": 20000` in `site.config.json` to make the build stop rather than go over.

**Visitor total.** The number at the bottom of the site comes from a small Cloudflare Worker in `counter/`, because GitHub Pages can't count. It stores one number and nothing about the visitor. Put its address in `site.config.json` as `visitorCounter`. Leave that empty and no number shows. To set it up in your own Cloudflare account, run this in the `counter` folder:

```bash
npx wrangler deploy
```

A browser is counted once, with a note in its local storage. The same person on a phone and a laptop counts twice, and someone who clears their browser counts again. People who block storage aren't counted. Cloudflare's free plan is enough for about 100,000 page views a day. Past that the number disappears until the next day, and the rest of the site keeps working.

**Visit statistics.** Put your Cloudflare Web Analytics token in `site.config.json` as `cloudflareAnalyticsToken`. Use the manual setup, and leave automatic setup off. Cloudflare's script reports the page address, which would include the country and year, so it runs in an empty frame and only ever sees `/count/home` or `/count/receipt`. The cost is that you won't see which countries are popular or which sites send visitors.

## Update the data once a year

```bash
pip install openpyxl xlrd babel
```

```bash
npm run data:fetch -- --refresh
```

Now set the new `retrieved` dates in `data/config/sources.json`. The newest one decides the last birth year: with a date in 2027, birth years run to 2026. `npm run data` stops if you forget.

```bash
npm run data && npm run build && npm test
```

You also need `pdftotext` (from poppler-utils) and `unzip`.

- The fetch script lists anything it couldn't download. Some sites refuse automated downloads. Open the page in a browser and save it under `data/raw` with the name shown.
- A few addresses change every year: the World Bank gold file, the RBI gold table, the Pakistan supplement and the Oktoberfest file. They're at the top of `scripts/fetch/all.py`. The World Bank fuel file is at the top of `scripts/fetch/more.py`.
- Numbers in `data/manual` were copied by hand from documents. Each file names its document. India's postcard and letter prices and its press-reported petrol prices are there.
- Two sources for the same item are only joined if they agree within 7% in the years they share.

## Add or change things

**An item in a country that has a basket.** Edit `data/baskets/<country>.json`. An item points to a file in `data/series`:

```json
{"id": "bread", "name": {"en": "Bread, 1 loaf"}, "series": "xx_bread", "tier": "official", "group": "retail"}
```

The series file holds the yearly prices, the newest price, and the id of the source in `data/config/sources.json`. Most are written by `scripts/extract.py`. For a few numbers from a document, copy the layout of `data/manual/in_postcard.json`. Use `"group": "retail"` for everyday items, which count in the total, and `"ref"` for the rest. `"farm"` is for what farmers were paid: those lines only show when a receipt has fewer than six shop items, and never count in the total. `"old": true` in `data/countries` marks a last known price: the source stopped publishing it, so the line says when. `scripts/build_data.py` sets it.

**A country.** Every country with World Bank data is already included. To give one real shop items, add `data/baskets/<country>.json`. If it changed its currency, add the change to `scripts/make_eras.py` and run `python3 scripts/make_eras.py --verify`.

**Press-reported items.** They only appear if their id is in `data/config/press_approved.json`. On now: ADAC's petrol and diesel prices for Germany (up to 2004) and freefincal's petrol prices for Delhi (1989 to 2001). The sources page marks them as press. To turn one off, delete its id, run `python3 scripts/build_data.py` and build again.

**A language.** Copy `src/i18n/en.json` and translate it. Item and country names take more languages next to `"en"`. The code reads both, but the build makes only the English site today. A second language needs its own addresses, and those pages count towards the file limit.

## Licences

The prices belong to their publishers. Each one is credited on the site's sources page. All of them are public web pages. The owner decided on 1 January 2027 to launch without asking the sources for permission. The last column records what is known about each source's terms. If a source ever objects, take its item out of `data/baskets/` (or its id out of `data/config/press_approved.json`), run `python3 scripts/build_data.py` and build again.

<!-- licences -->

| Source | Licence | Kind | Terms |
|---|---|---|---|
| [World Bank, Consumer price index (FP.CPI.TOTL)](https://data.worldbank.org/indicator/FP.CPI.TOTL) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | official | Terms read, fine with credit |
| [World Bank, GDP per capita in current local currency (NY.GDP.PCAP.CN)](https://data.worldbank.org/indicator/NY.GDP.PCAP.CN) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | official | Terms read, fine with credit |
| [World Bank, Official exchange rate (PA.NUS.FCRF)](https://data.worldbank.org/indicator/PA.NUS.FCRF) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | official | Terms read, fine with credit |
| [World Bank, Commodity Price Data ("Pink Sheet"), gold](https://www.worldbank.org/en/research/commodity-markets) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | official | Terms read, fine with credit |
| [The Economist, Big Mac index](https://github.com/TheEconomist/big-mac-data) | [CC BY 4.0 (data), MIT (code)](https://github.com/TheEconomist/big-mac-data#licence) | official | Terms read, fine with credit |
| [World Food Programme, Global Food Prices](https://data.humdata.org/dataset/global-wfp-food-prices) | [CC BY-IGO 3.0](https://creativecommons.org/licenses/by/3.0/igo/) | official | Terms read, fine with credit |
| [European Commission, Weekly Oil Bulletin](https://energy.ec.europa.eu/data-and-analysis/weekly-oil-bulletin_en) | [CC BY 4.0 (Commission reuse policy)](https://commission.europa.eu/legal-notice_en) | official | Reuse notice not read. |
| [US Bureau of Labor Statistics, Average Price Data (through FRED)](https://www.bls.gov/cpi/factsheets/average-prices.htm) | [US public domain](https://www.bls.gov/bls/linksite.htm) | official | Terms read, fine with credit |
| [US Energy Information Administration, Annual Energy Review, table 5.24](https://www.eia.gov/totalenergy/data/annual/) | [US public domain](https://www.eia.gov/about/copyrights_reuse.php) | official | Reuse notice not read. |
| [US Postal Service, Rates for Domestic Letters](https://about.usps.com/who/profile/history/domestic-letter-rates-since-1863.htm) | Factual rates, credited to USPS | official | No reuse terms found on the history page. |
| [UK Office for National Statistics, average retail prices (MM23)](https://www.ons.gov.uk/economy/inflationandpriceindices/datasets/consumerpriceindices) | [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/) | official | Terms read, fine with credit |
| [Petroleum Planning & Analysis Cell, Government of India](https://ppac.gov.in/retail-selling-price-rsp-of-petrol-diesel-and-domestic-lpg/rsp-of-petrol-and-diesel-at-delhi-up-to-15-6-2017) | Government publication, credited | official | No terms page found. |
| [Reserve Bank of India, Handbook of Statistics on Indian Economy](https://www.rbi.org.in/Scripts/PublicationsView.aspx?id=23860) | [May be reproduced accurately with acknowledgement](https://www.rbi.org.in/Scripts/Disclaimer.aspx) | official | Terms read, fine with credit |
| [Statistics Bureau of Japan, Retail Price Survey](https://www.stat.go.jp/english/data/kouri/index.html) | [Free to reuse with citation](https://www.stat.go.jp/english/info/riyou.html) | official | Terms read, fine with credit |
| [German Federal Film Board (FFA), cinema results](https://www.ffa.de/marktdaten.html) | [Factual figures, credited to FFA; no reuse licence stated](https://www.ffa.de/impressum.html) | official | The site states no reuse licence. |
| [City of Munich, Oktoberfest open data](https://opendata.muenchen.de/dataset/oktoberfest) | [Data licence Germany, attribution 2.0](https://www.govdata.de/dl-de/by-2-0) | official | Terms read, fine with credit |
| [ADAC, fuel price development since 1950](https://www.adac.de/verkehr/tanken-kraftstoff-antrieb/deutschland/kraftstoffpreisentwicklung/) | Copyright ADAC; single figures quoted with credit | press | Copyright ADAC. Used with credit; permission not asked. |
| [INSEE, average retail prices (BDM)](https://www.insee.fr/fr/statistiques/series/102342213) | [Licence Ouverte / Open Licence 2.0](https://www.insee.fr/fr/information/2381863) | official | Licence page not read. |
| [Statistics Canada, average retail prices (tables 18-10-0002 and 18-10-0245)](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810024501) | [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence) | official | Licence page not read. |
| [Statistics Canada, average retail prices for gasoline (table 18-10-0001)](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=1810000101) | [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence) | official | Licence page not read. |
| [ANP, Brazilian National Petroleum Agency, fuel price survey](https://www.gov.br/anp/pt-br/assuntos/precos-e-defesa-da-concorrencia/precos/precos-revenda-e-de-distribuicao-combustiveis/serie-historica-do-levantamento-de-precos) | [CC BY-ND 3.0 (gov.br site content)](https://creativecommons.org/licenses/by-nd/3.0/) | official | The licence does not allow changed versions ("ND"). The site shows yearly averages worked out from monthly figures. ANP not asked. |
| [Ipeadata, minimum wage in force](http://www.ipeadata.gov.br/ExibeSerie.aspx?serid=1739471028) | Government publication, credited | official | Ipea's other sites allow copying with credit. We found no separate terms for this database. |
| [Ipeadata / Central Bank of Brazil, commercial exchange rate](http://www.ipeadata.gov.br/ExibeSerie.aspx?serid=38590) | Government publication, credited | official | Ipea's other sites allow copying with credit. We found no separate terms for this database. |
| [DIEESE, cost of the basic food basket in São Paulo, through Ipeadata](http://www.ipeadata.gov.br/Default.aspx) | Published in a public government database, credited | official | We found no reuse terms from DIEESE. The figures are in Ipeadata, the Brazilian government's public database. |
| [Ipeadata / Eletrobrás and ANEEL, average household electricity tariff](http://www.ipeadata.gov.br/Default.aspx) | Government publication, credited | official | Ipea's other sites allow copying with credit. We found no separate terms for this database. |
| [Philippine Statistics Authority, OpenSTAT retail prices](https://openstat.psa.gov.ph/) | Open data, credited to PSA | official | The terms page would not load. |
| [Pakistan Economic Survey, statistical supplement, tables 7.8 to 7.12](https://www.finance.gov.pk/survey_2026.html) | Government publication, credited | official | The terms page would not load. |
| [Nigeria National Bureau of Statistics, Premium Motor Spirit Price Watch](https://nigerianstat.gov.ng/elibrary) | Government publication, credited | official | No terms found. |
| [freefincal.com, compiled Delhi petrol price list](https://freefincal.com/india-petrol-diesel-historical-price-data/) | Copyright of the site; single figures quoted with credit | press | Copyright of the site. Used with credit; permission not asked. |
| [Union Budget speeches and memoranda, Government of India; India Post tariff page](https://www.indiabudget.gov.in/bspeech.php) | Government publication, credited | official | No terms page read. |
| [FAO, FAOSTAT Producer Prices](https://www.fao.org/faostat/en/#data/PP) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | official | FAO's database terms say CC BY 4.0 unless a dataset says otherwise; known from search results, the page itself was not opened. |
| [Eurostat, Electricity prices for households (nrg_pc_204)](https://ec.europa.eu/eurostat/databrowser/view/nrg_pc_204/default/table) | [CC BY 4.0 (Commission reuse policy)](https://ec.europa.eu/eurostat/help/copyright-notice) | official | Terms read: free to reuse with credit, and changes must be stated. |
| [FAO, Food Price Monitoring and Analysis](https://fpma.fao.org/giews/fpmat4/) | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | official | Covered by FAO's general database terms (CC BY 4.0) as far as we can tell. The tool shows no separate licence. |
| [World Bank: GIZ fuel price survey (1991-2016) and Global Fuel Prices Database (today)](https://datacatalog.worldbank.org/search/dataset/0066829/global-fuel-prices-database) | [CC BY 4.0 (survey), Open Database License (database)](https://opendatacommons.org/licenses/odbl/1-0/) | official | Licences read on the World Bank's data pages. The Open Database License asks for the notice shown with the source. |
| [International Telecommunication Union, cost of a local call, through the World Bank's WDI Archives (IT.MLT.CLCL.CD)](https://datacatalog.worldbank.org/search/dataset/0037712/world-development-indicators) | [CC BY 4.0, with credit to the ITU](https://datacatalog.worldbank.org/public-licenses#cc-by) | official | Licence of the archive read on the World Bank's pages. They ask for credit to the ITU. |

<!-- /licences -->

The typefaces are IBM Plex Mono and Bowlby One, both under the SIL Open Font Licence (see `fonts/`). They're cut down to the letters the site uses, and renamed because that licence requires it.

## What I assumed

**Prices**
- "Then" is the average for the birth year. Indian postage is the rate in force on 1 July, and years when it changed are left out.
- "Now" is the newest figure from the same source, with its date on the receipt. India's market food prices end in 2023, and the UK's average prices end in January 2025.
- Indian gold and silver follow the financial year that starts in the birth year. So do Pakistan's shop prices.
- Gold elsewhere is the world price at the official exchange rate, not a shop price.
- Farm prices (FAO) fill receipts with fewer than six shop items. The FAO doesn't say which currency its oldest figures are in. A price is used only if one currency fits both the FAO's own converted column and general inflation, and if it is within 2.5 times of the next year after inflation. `data/config/farm.json` lists the products.
- Petrol outside the EU and the main countries comes from a survey every two or three years. A country is used only if the survey and the World Bank's newer database agree where they meet. Countries where the official exchange rate was far from the street rate are left out for those years (`streetRate` in `data/config/countries.json`).
- FAO shop prices are used only for foods the World Food Programme doesn't cover in that country.
- Lines carry a note when the official rate was about to collapse, as in Nigeria in 1998. In the pictures the note is marked †.
- GDP per person is on the receipt as a yardstick and says it isn't a salary. It never counts as a price jump or appears in a post.
- "One of each" only adds up everyday items. It isn't an official basket.
- A country that changed its currency shows the money that was legal tender on 1 July of that year.

**Left out**
- Zimbabwe, Venezuela and Somalia, because their figures can't be converted honestly.
- Places the World Bank has no usable figures for, such as Taiwan, Cuba and North Korea.
- Any year with fewer than three lines.

**The site**
- Birth years end in 2025 or 2024, depending on the country's newest data.
- The print button makes the receipt in the page, so the year isn't sent anywhere. Opening or reloading a receipt's address does show that address to the host, like on any website.
- The second receipt's country and year sit after a `#` in the link. Browsers never send that part.
