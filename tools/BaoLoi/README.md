# BaoLoi: report a mistake without a GitHub account

For the maintainer. A small web form (page text in Vietnamese) on one Cloudflare Worker with a D1 database. It is
live at <https://sims4-viet-hoa-bao-loi.huuhungn.workers.dev> since 2026-12-25, in the maintainer's personal Cloudflare account.
The commands run in this folder and need Node.js 22.19 or newer; `npx` downloads Wrangler, there is nothing else to install.

## What it stores

One row per report in the table `reports`: the time (UTC), the kind (`dich` for a translation, `cai-dat` for an install
problem) and the text of the fields. No name, e-mail address, cookie or IP address.

- The IP address is only the key of the Cloudflare rate limiter (2 reports a minute). It is never written to the database.
- Workers Logs are off in `wrangler.jsonc`, because they keep request details. Turning them on breaks the promise on the page.
- At most 1000 reports a day (UTC) and 10000 in total are accepted, which stays below the 500 MB of a free D1 database.
  The total runs from the oldest to the newest report, so only deleting the oldest ones makes room. The limits are in `limits.mjs`.
- No address on the site shows reports. Only someone with access to the Cloudflare account can read them.
- People may still write personal data in a text field. Do not publish the CSV files; `.gitignore` keeps them out of git.

Images cannot be sent. The page links to the GitHub form for that.

## Run it locally

```sh
npx wrangler@4.177.0 d1 migrations apply DB --local
npx wrangler@4.177.0 dev --local
node lay-bao-cao.mjs --local
node --test bao-loi.test.mjs
```

The local database lives in `.wrangler/`; delete that folder to start again, and `bao-cao/local` with it.
Otherwise the script looks for ids after the last file and says "No new reports" for the new database.

## Deploy

For a change to the code, only step 5 is needed; after a new file in `migrations/`, steps 4 and 5. All steps are for a new account.
If Wrangler on your computer is signed in to another account, set `XDG_CONFIG_HOME` to an empty folder before step 1 and
keep it set for every command here, `lay-bao-cao.mjs` included. That folder then holds a separate login.

1. `npx wrangler@4.177.0 login`
2. `npx wrangler@4.177.0 d1 create sims4-viet-hoa-bao-loi`. If it offers to edit `wrangler.jsonc`, answer no.
3. Put the printed id in `database_id` in `wrangler.jsonc`.
4. `npx wrangler@4.177.0 d1 migrations apply DB --remote`
5. `npx wrangler@4.177.0 deploy`. It prints the address, `https://sims4-viet-hoa-bao-loi.<account subdomain>.workers.dev`.
   The account subdomain is public: check that it is a name you want people to see.
6. Send one report from the page, fetch it with `node lay-bao-cao.mjs`, then add the address to the main README.

## Read the reports

`node lay-bao-cao.mjs` saves the reports that were not fetched yet to `bao-cao/remote/bao-cao-<first id>-<last id>.csv`.
Keep these files (or at least the newest): their names tell the script where to continue. Delete the folder to fetch everything again.
The files open in Excel. If everything lands in one column, use *Data > From Text/CSV*. The script writes every `"` as `”`
and adds a `'` before a leading `=`, `+`, `-` or `@`, so that Excel does not run the text as a formula. D1 keeps the original text.

## Delete old reports

Fetch them first, then:

```sh
npx wrangler@4.177.0 d1 execute DB --remote --command "DELETE FROM reports WHERE created_at < date('now', '-90 days')"
```

Cloudflare can still restore deleted rows for 7 days (30 on a paid plan) through D1 Time Travel. Delete the CSV files as well.

## Take it down

`npx wrangler@4.177.0 delete` removes the page and keeps the reports. `npx wrangler@4.177.0 d1 delete sims4-viet-hoa-bao-loi` then deletes
the database with everything in it, which cannot be undone. Remove the link from the main README too,
and move the folder `bao-cao/remote` away: a new database starts at id 1 again, and the script would say "No new reports".
