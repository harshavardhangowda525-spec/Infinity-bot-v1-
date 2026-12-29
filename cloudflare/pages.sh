#!/bin/sh
# Gets the pages ready for Cloudflare: cloudflare/site for the app, cloudflare/fonts for published websites.
cd "$(dirname "$0")" && rm -rf site sitefonts && cp -r ../web site && mkdir sitefonts && cp -r ../web/fonts sitefonts/fonts
sed 's/<html /<html data-online /' ../web/index.html > site/index.html
