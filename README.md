# Friday Santhai · வெள்ளிச் சந்தை

A free phone app for the weekly Friday vegetable market:

- Tap pictures (Tamil + English names) to build the to-buy list, tick items off with price and vendor
- Expiry estimates and a "cook today" list at home
- Price history by vendor, and daily **Sulur Uzhavar Sandhai** prices from the government Agmarknet feed (data.gov.in)

Everything you enter stays on the phone. Open the GitHub Pages link in Chrome on Android and choose **Install app**.

## How it updates
- `Update prices and publish app` runs every morning: fetches uzhavar prices (needs the `DATA_GOV_KEY` secret) and publishes the site.
- `Build vegetable photos` finds freely licensed photos on Wikimedia Commons (public domain / CC0 / CC BY / CC BY-SA only), removes the background and writes `img/credits.json`. Force a photo in `scripts/photo_overrides.json`: `{"tomato": "File:Exact name.jpg"}`, or `null` to keep the drawing.

Photo credits are listed inside the app (Prices tab → Photo credits).
