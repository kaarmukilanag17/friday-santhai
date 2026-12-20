# Friday Santhai · வெள்ளிச் சந்தை

A free, offline-friendly phone app for the weekly Friday vegetable market (santhai): plan what to buy, tick it off at the market with the price you paid, and keep track of what needs cooking first at home. Tamil and English throughout.

**Open the app:** https://kaarmukilanag17.github.io/friday-santhai/

<p>
  <img src="docs/screen-add.png" width="200" alt="Add screen: tiles of vegetables and fruits with photos, Tamil and English names">
  <img src="docs/screen-list.png" width="200" alt="List screen: to-buy list with amounts, last price paid and tick buttons">
  <img src="docs/screen-home.png" width="200" alt="At home screen: items sorted by freshness with cook-today warnings">
  <img src="docs/screen-price.png" width="200" alt="Prices screen: link to Sulur Uzhavar Sandhai prices and spend per trip">
</p>

## What it does

| Tab | What you do there |
|---|---|
| **சேர் · Add** | Tap a tile to put it on the list, tap again to take it off. 55 santhai items in காய் / கீரை / கிழங்கு / பழம், searchable in Tamil or English ("thakkali" works). Save a **usual basket** once and add it every week in one tap. |
| **பட்டியல் · List** | Set amounts in kg, bunch (கட்டு), piece or heap. Each item shows what you paid last time and where. At the santhai, tick an item and enter the price and vendor; the day's total adds up. **Done shopping** moves everything home. |
| **வீட்டில் · At home** | Use-by dates are estimated automatically (fridge or room temperature). Freshness bars go green → yellow → red, with **Cook today** at the top. Mark items eaten or tossed. |
| **விலை · Prices** | One tap opens today's **Sulur Uzhavar Sandhai** prices (Commodity Online). Below: spend per trip, this week vs last week for every item, and the cheapest vendor this month. Backup and restore live here too. |

## Install on an Android phone

1. Open **https://kaarmukilanag17.github.io/friday-santhai/** in **Chrome**.
2. Tap **⋮ → Install app** (or **Add to Home screen**). A Friday Santhai icon appears.
3. Open it once with internet. After that it works offline at the market.

Updates arrive automatically the next time the app is opened with internet.

## Where the data lives

Everything you enter (lists, prices, vendors, what's at home) is stored **only on that phone**, in the browser's storage. Nothing is sent anywhere and there's no account.

- Clearing Chrome's "cookies and site data" or uninstalling the app erases it.
- Use **Prices → Copy backup** now and then and send the text to yourself (e.g. on WhatsApp). **Restore from backup** brings it back on any phone.

## Photos

30 items use real, freely licensed photos from **Wikimedia Commons** (public domain, CC0, CC BY or CC BY-SA only), cut out onto a white background. The other items use simple drawings until a good free photo is found. Photographer and licence for every photo are listed in the app (**Prices → Photo credits**) and in [`img/credits.json`](img/credits.json). [`img/review.jpg`](img/review.jpg) shows them all on one sheet.

## How it's built

- A single page, [`index.html`](index.html), with the item list in [`catalog.js`](catalog.js), plus a small service worker ([`sw.js`](sw.js)) for offline use and a [`manifest.json`](manifest.json) so it installs like an app. No build step, no server, no accounts.
- Hosted free on **GitHub Pages**. [`.github/workflows/site.yml`](.github/workflows/site.yml) publishes the site on every change.
- [`.github/workflows/photos.yml`](.github/workflows/photos.yml) runs [`scripts/fetch_photos.py`](scripts/fetch_photos.py) when the photo choices change: it searches Commons, checks the licence, removes the background (rembg) and writes `img/<item>.webp` and the credits.
  - To use a specific photo, add it to [`scripts/photo_overrides.json`](scripts/photo_overrides.json), e.g. `"tomato": ["Exact Commons file name.jpg"]`. Use `null` to keep the drawing.
- [`scripts/items.json`](scripts/items.json) lists the items with their photo searches and market-name patterns. Names, Tamil spellings, drawings and shelf-life days live in [`catalog.js`](catalog.js).

### Uzhavar santhai prices

The app links to [Commodity Online's Sulur Uzhavar Sandhai page](https://www.commodityonline.com/mandi/tamil-nadu/coimbatore/sulur-uzhavar-sandhai), which republishes the government's daily Agmarknet prices. An automatic daily fetch from data.gov.in ([`scripts/fetch_uzhavar.py`](scripts/fetch_uzhavar.py)) is built in but **switched off**: data.gov.in refuses requests from GitHub's servers, and it doesn't allow web pages to read it directly. Removing the two "switched off" lines at the top of the script turns it back on, for example if it's moved to a host in India.

## Cost

Free to run: GitHub Pages and GitHub Actions on a public repository, Wikimedia Commons photos, and the app itself stores nothing online.
