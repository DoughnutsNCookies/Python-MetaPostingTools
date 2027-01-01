# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this repo does

CLI tools for the full Schuah Solutions blog publishing and social media workflow. The landing page repo lives at `C:\Code\WebApp-SchuahSolutions-WebDevLandingPage\`.

- **`blog_publish.py`** — Publishes a blog to the live site: copies markdown, updates paths.ts, converts the cover to WEBP, commits and pushes to the landing page's `main`. Always works in its own detached checkout of `main` (`sessions\landing-publish`, created automatically), never in the landing page folder, which may be on another branch
- **`blog_convert.py`** — Converts a PNG blog cover image to WEBP and saves it to the landing page's `public/blogs/` directory
- **`meta_post.py`** — Schedules an image post to Facebook and Instagram via Meta Business Suite (Playwright browser automation).
- **`linkedin_post.py`** — Schedules an image post to the Schuah Solutions LinkedIn company page. Add `--post-now` to publish immediately.
- **`scheduling.py`** — Shared by both posting scripts. Both take the same flags:
  - `--type blog|testimonial|portfolio` (required) — default day Tuesday / Thursday / Wednesday, always 10:00 AM MYT
  - `--weekday mon..sun` — override the default day (e.g. `--weekday thu`)
  - `--week N` — 1 = the coming occurrence of that day (today counts if it's that day and before 10 AM), 2 = the week after, etc.
  - Always pass identical flags to both scripts so Meta and LinkedIn land on the same date.
- **`render_blog_graphics.py`** — Renders a blog's square social post and landscape website cover from an SVG drawing and a three-part title (uses `assets/Anton-Regular.ttf` and `assets/logo.webp`).
- **`plan_blog_batch.py`** — Prints (JSON) the Tuesdays the monthly blog run must fill (rest of this month) and every existing post's title/slug/date. See Monthly Blog Batch below.
- **`meta_pending.py`** — Waiting list for Meta posts more than 29 days out (`add` / `due` / `done`), kept in `sessions\meta_pending\`.
- **`portfolio_screenshots.py`** — Captures a client site's homepage: square 1026×1026 and landscape 2052×1026.
- **`portfolio_publish.py`** — Adds a client site to the schuahsolutions.com portfolio (entry in `PortfolioSection.tsx` + WebP), skipping sites already there.
- **`post_log.py`** — Which portfolio / testimonial is on which day (`sessions\portfolio_schedule.json`, `sessions\testimonial_schedule.json`); `next testimonial N` gives the next free Thursdays. The planner and the feed check read it.
- **`render_testimonial_graphic.py`** — Renders a testimonial's 1080×1080 post from a WhatsApp screenshot and a three-part headline.
- **`setup_meta_browser.py`** — Opens real Chrome on the Meta profile (`sessions/chrome_profile_meta`) so the user can log in. `meta_post.py` drives that same profile.
- **`setup_linkedin_browser.py`** — One-time login helper for LinkedIn: opens a browser for manual login, saves session to `sessions/session_linkedin.json`. Must be run directly from a terminal (uses `input()`).
- **`gbp_post.py`** — ⚠️ NOT YET ACTIVE. Google Business Profile post automation. Pending GBP API access approval (requested, ETA 7–10 business days). Once approved, replace the Playwright approach in this file with the proper API calls using `client_secret.json` + `token_gbp.json`.
- **`setup_gbp.py`** — ⚠️ NOT YET ACTIVE. GBP auth setup, to be wired up once API access is granted.

## Setup

```bash
py -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

Create `.env` from `.env.example`. Run `setup_meta_browser.py` once to authenticate with Meta. Run `setup_linkedin_browser.py` once to authenticate with LinkedIn. Sessions are saved to `C:\Code\Python-MetaPostingTools\sessions\` and shared across all worktrees — you only need to log in once per platform.

## Landing page

The landing page is a Next.js 15 App Router site. All npm commands run from `C:\Code\WebApp-SchuahSolutions-WebDevLandingPage\landing-page\`:

```bash
npm run dev     # Start dev server at localhost:3000
npm run build   # Production build
npm run lint    # ESLint with Next.js rules
```

**Key directories** (all under `landing-page/src/`):

- `app/(pages)/` — All routes, grouped by section (about, services, locations, legal, etc.)
- `app/sections/` — Full-width page sections (Hero, Pricing, FAQs, Testimonials, etc.)
- `app/components/` — Smaller reusable UI components
- `app/lib/blogs.ts` — Auto-discovers all `.md` files; infers `coverImagePath` as `/blogs/{slug}.webp`
- `app/api/` — Email submission via Nodemailer + Zapier webhook
- `blogs/` — Markdown files, one per blog post
- `../public/blogs/` — WebP cover images, one per blog post

**Central config:** `landing-page/template.config.ts` — defines the entire color palette, fonts, metadata, and analytics IDs (GA + Facebook Pixel). Change colors/branding here first.

A blog post requires three things in the landing page repo: a markdown file at `src/blogs/<slug>.md`, an entry in `src/app/paths.ts`, and a cover image at `public/blogs/<slug>.webp`. `blog_publish.py` handles all three automatically.

## Testimonial Posting Workflow

Sean sends WhatsApp chat screenshots from happy clients — one or several at a time. Each becomes a Thursday 10:00 AM post on Facebook/Instagram and LinkedIn, queued after the last scheduled testimonial. No Canva (the big design is too large for the connector); the graphic is rendered locally.

**Feed order check first.** Sean's feed must go blog (Tue) → portfolio (Wed) → testimonial (Thu) every week. Get the dates with `venv\Scripts\python post_log.py next testimonial <N>` (N = number of screenshots). For each date, check with `venv\Scripts\python plan_blog_batch.py` (`existing_posts` dates) and `venv\Scripts\python post_log.py list portfolio` that the same week's Tuesday has a blog and its Wednesday has a portfolio. If either is missing — for example the month is paused (Monthly Batch, Step 0c) — don't schedule that one; tell Sean which slot is empty. Testimonials for a later month whose blogs/portfolios aren't scheduled yet can wait: say so and schedule them after that month's run.

### Step 1 — Graphic

Copy each screenshot into `batch\t<N>-chat.png`. Write a short headline about what the client said, in three parts (dark prefix / accent highlight / optional dark suffix, two lines at most), then:

```bash
venv\Scripts\python render_testimonial_graphic.py batch\t1-chat.png --prefix "Walk-ins still lead, but " --highlight "Google Ads orders are coming in" --suffix "." --accent "#3d85c6" --out batch\t1.png
```

1080×1080: logo, Anton headline, the chat screenshot below it with rounded corners. Look at it; if a word ends up alone on the last line, reword.

### Step 2 — Caption

Same shape as past testimonial captions: a one-line hook with an emoji; what happened, quoting the client exactly as in the chat (their words, their spelling); a 💡 line on why it matters; "With us, you get:" and three ✅ lines; a 🔥 question; `📩 WhatsApp me today and …`. Don't invent details the chat doesn't show, and don't guess the client's gender (say "the client" / "they"). Save as `batch\t<N>.caption.txt`.

### Step 3 — Schedule, log, archive

```bash
venv\Scripts\python meta_post.py batch\t1.png --caption-file batch\t1.caption.txt --type testimonial --date <YYYY-MM-DD>
venv\Scripts\python -u linkedin_post.py batch\t1.png --caption-file batch\t1.caption.txt --type testimonial --date <YYYY-MM-DD>
venv\Scripts\python post_log.py add testimonial <YYYY-MM-DD> "<short description>"
```

Then copy `batch\t1.png` to `C:\Users\schuah\Downloads\testimonial-<YYYY-MM-DD>.png` and empty `batch\`. Same Meta exit codes as the blogs (exit 5: `meta_pending.py add t-<date> <date> <png> <caption> testimonial`).

If a "Testimonials need refilling" reminder is still unticked under **\[Claude\]** in Notion and Sean has now sent enough to cover the next two weeks, tell him in chat so he can tick it. Don't tick it yourself.

---

## Portfolio Batch (part of the monthly run — Wednesdays 10:00 AM)

One finished client website per Wednesday, taken from Sean's Notion list, posted to Facebook/Instagram and LinkedIn. Runs as Part B of the Monthly Batch below; same standing approval.

**Source:** Notion page "To-do List" (`1b28cb0d30cb8042b09df9ce365c5905`) → section **Projects** → the **Social Media** to-do and the URLs nested under it. Unticked URLs are waiting, top first. After a site is scheduled on both platforms, tick its checkbox (`notion-update-page`, replacing `- [ ] [url](url)` with `- [x] [url](url)`), so the next run doesn't post it again.

**Google Business Profile:** not part of this. Every site on the Social Media list as of 2026-11-01 is already in the GBP photos, and Sean uploads new ones himself.

### P1 — Screenshots

```bash
venv\Scripts\python portfolio_screenshots.py <url> --square batch\<domain>-square.png --landscape batch\<domain>-landscape.png
```

Plain captures of the top of the homepage: square 1026×1026 (social posts), landscape 2052×1026 (website). Cookie banners and WhatsApp buttons are fine. Look at both; if the page hadn't finished loading (blank hero, spinner), run it again.

### P2 — Website portfolio

Read the site and decide its category: **landing** (one page built around a single offer and a WhatsApp/form CTA), **ecommerce** (products with a cart/checkout), or **standard** (a multi-page business site). Then:

```bash
venv\Scripts\python portfolio_publish.py <url> "<Business name>" <category> batch\<domain>-landscape.png
```

It does nothing if the site is already in `PortfolioSection.tsx`. Otherwise it adds the entry at the top of its category, saves the screenshot as `public/section/portfolio/<domain>.webp`, and pushes to the landing page's `main` (live).

### P3 — Caption

```
🎉 [Business] has now officially launched its website with us!

[Short description about the business, 1-2 lines]

Visit at [website domain]

🔍 Looking to get a website for your own business?

🔥 We’re running a promotion of only RM399 (instead of RM2840) for a professional website to celebrate our anniversary!

⭐ No down payments and hidden costs. Guaranteed.
```

Write the 1–2 description lines yourself from the client's website: what the business does, for whom, where, and one concrete fact (services, areas, prices). Plain language, no buzzwords. `Visit at` takes the full URL. Save as `batch\<domain>.caption.txt`.

### P4 — Schedule

```bash
venv\Scripts\python meta_post.py batch\<domain>-square.png --caption-file batch\<domain>.caption.txt --type portfolio --date <YYYY-MM-DD>
venv\Scripts\python -u linkedin_post.py batch\<domain>-square.png --caption-file batch\<domain>.caption.txt --type portfolio --date <YYYY-MM-DD>
venv\Scripts\python post_log.py add portfolio <YYYY-MM-DD> <domain>
```

Same exit codes as the blogs. On Meta exit 5 (more than 29 days out), `meta_pending.py add <domain> <date> batch\<domain>-square.png batch\<domain>.caption.txt portfolio`. Log the date once LinkedIn is scheduled, then tick the URL in Notion.

### P5 — Low-list warning (after the month's portfolios are done)

Count the unticked URLs left under Social Media. If that's fewer than the planner's `next_month_wednesdays`, next month will pause (Step 0c), so warn Sean a month ahead with this reminder (see Notion reminders, under Step 7):

```
Schuah Solutions portfolio posts: top up the list — <N> sites left under Projects → Social Media, but <Month> has <M> Wednesdays. Add at least <M − N> more before 1 <Month> <YYYY>, or <Month>'s posts pause.
```

---

## Monthly Blog Batch (automated — 1st and 15th of each month, 7:00 AM)

A scheduled task runs this in `C:\Code\Python-MetaPostingTools`. Part A: Claude writes the blogs itself, publishes them, and schedules one per Tuesday 10:00 AM MYT on Facebook/Instagram, LinkedIn and Google Business Profile. Part B: one portfolio per Wednesday 10:00 AM (see Portfolio Batch above). Testimonials (Thursdays) stay manual. The 1st does the month. The 15th normally only clears the Meta waiting list (Step 0b): Meta schedules at most **29 days** ahead, so a Tuesday/Wednesday on the 30th/31st can't reach Meta from the 1st.

**Standing approval (Sean, 2026-11-01):** the whole run is hands-off. Write and publish the blogs, draw the graphics, and schedule every post without asking. Sean reviews after they're posted. Don't touch the Canva designs (testimonials still live there).

### Step 0 — Plan

```bash
venv\Scripts\python plan_blog_batch.py
```

`tuesdays_to_fill` lists the dates: every Tuesday after the last blog's date through the end of this month (4 or 5 on the 1st, usually none on the 15th). Work through them **oldest first and finish each blog on every platform before starting the next** — on a 1st that's a Tuesday, the first post is only three hours away. Put all working files in `batch\` (git-ignored); the Claude in Chrome upload tool only accepts files inside this folder.

### Step 0b — Meta waiting list

```bash
venv\Scripts\python meta_pending.py due
```

For each entry, run `meta_post.py <image> [<slug>] --caption-file <caption> --type <type> --date <date>` with the paths it lists (pass the slug only for `blog`; entries without a `type` are blogs). On exit 0, `venv\Scripts\python meta_pending.py done <slug>`. Entries marked `"missed": true` are past — report them and `done` them. Do this before Step 1.

### Step 0c — Feed check (before anything new is scheduled)

`wednesdays_to_fill` (from Step 0) lists this month's open Wednesdays. Count the unticked URLs under Notion's Social Media list (Portfolio Batch, Source).

**If there are fewer unticked URLs than open Wednesdays, pause the month.** Sean wants every week to be blog → portfolio → testimonial, never a gap. So:
1. Schedule nothing new this month: no blogs (Part A), no portfolios (Part B).
2. Take down anything already scheduled for this month's remaining weeks that would break the pattern — blog, portfolio or testimonial posts on Facebook/Instagram (Meta Business Suite → Planner), LinkedIn (company page → scheduled posts) and Google Business Profile (posts list). Use Claude in Chrome with Sean's own signed-in Chrome. Delete only posts dated in this month; screenshot each one before deleting. Remove this month's entries from the Meta waiting list with `meta_pending.py done`. Blogs already live on the website stay.
3. Report: how many URLs Sean needs to add to Notion, and every post you took down (platform, date, title).

If `tuesdays_to_fill` and `wednesdays_to_fill` are both empty and nothing was due, skip to Step 7 (the testimonial refill check still runs), then report.

**Part A (blogs) is Steps 1–6 below. Part B (portfolios) is P1–P4 in Portfolio Batch, once per open Wednesday, oldest first, taking the unticked Notion URLs top first, then P5. Do the blog for each week, then that week's portfolio.**

### Step 1 — Write the blog

- **Topic:** something a Malaysian small-business owner actually types into Google: "how much does…", "why isn't my…", "do I need…", "X vs Y", "how to…", with a location (Shah Alam, Klang Valley, KL, Selangor) or industry where natural. The goal is SEO. Don't repeat or near-repeat anything in `existing_posts`, and vary the batch (websites, SEO, Google Business Profile, Google/Meta ads, specific industries).
- **Voice:** read the 3 newest posts in `C:\Code\WebApp-SchuahSolutions-WebDevLandingPage\landing-page\src\blogs\` first and match them: short punchy lines, "you", RM prices, honest and slightly blunt, `##` sections, about 900–1,300 words. End with `## What Now?`, a pitch for the relevant Schuah Solutions service (website posts: `**RM399/month. No downpayment. No hidden fees. No BS.**`), then `Contact us below. **NOW.**`. No made-up client names, quotes or statistics.
- **Prices (Sean, 2026-11-21): every post uses the CURRENT price list.** All existing posts were moved from RM375 to RM399 that day. Other RM figures in the posts (market rates, ad budgets, examples) are not our prices. Current list: Website + SEO RM399/month; Website Only RM2,394 (6 x RM399); Landing Page RM1,197 (3 x RM399); E-commerce RM3,654 (6 x RM609); Google Ads RM1,599/month; Facebook Ads RM1,599/month; ads combo RM2,599/month; yearly renewal RM649 (RM999 for e-commerce); larger edits from RM150. The live source of truth is `landing-page/src/app/v2/PriceListSection.tsx`: read it before quoting a price.
- **Frontmatter:** `title` (the search query, sentence case), `description` (under 160 characters), `slug` (kebab-case of the title), `date` = the Tuesday as `"D MONTH YYYY"` with the month in capitals, e.g. `"3 NOVEMBER 2026"`. The date must be exact: it's how the next run knows this Tuesday is taken.
- **Internal links:** link 1–3 related existing posts as `/blogs/<slug>`, copying the `slug` from `existing_posts` exactly (slugs don't always match titles).
- Save as `batch\<slug>.md`.

### Step 2 — Captions

- **Facebook/LinkedIn caption** (`batch\<slug>.caption.txt`): same shape as past blog captions — a short hook, the pain point, an emoji list (✅ / ❌ / 🔍 / 📊), a closing "I broke down…" line, then `👉 https://schuahsolutions.com/blogs/<slug>`.
- **Google Business Profile text:** the same caption with the "I broke down…" line and the 👉 link line replaced by `Read it now by clicking on the "Learn more" button`. Max 1,500 characters.

### Step 3 — Illustration (SVG, drawn by a Fable sub-agent)

No Canva and no AI image credits. Sean chose Fable's drawings (2026-11-01): once the blogs are written, spawn **one** `Agent` with `model: "fable"` (`general-purpose`, foreground) to draw every illustration in the batch. Give it, for each blog, the title, a one-line subject idea, and the absolute output path `C:\Code\Python-MetaPostingTools\batch\<slug>.svg`, plus this spec word for word:

- `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 600">`, transparent background (no background rect).
- **Fill the frame:** the subject group spans at least 80% of the width or the height (roughly x 40–760, y 40–560). Small drawings get lost on Facebook.
- Flat cartoon / clip-art sticker style. Outlines `stroke="#2b2b2b"`, `stroke-width` 8–10 (5–7 for small inner details), round joins and caps. Soft flat fills; no gradients, filters, shadows or opacity tricks.
- One clear subject built from simple shapes, arranged as a single tidy group. Objects, not detailed faces.
- No text, letters, numbers or brand logos. Plain SVG elements only (path, rect, circle, ellipse, line, polygon, g, defs/use).
- Reply with just the file paths.

If a rendered graphic in Step 4 looks off (unclear subject, too small, broken shapes), `SendMessage` the same agent to redraw that one file, saying what's wrong. If spawning Fable fails, draw the SVG yourself to the same spec.

### Step 4 — Graphics

Split the title into prefix / highlighted keyword (2–5 words) / suffix, all non-empty, and pick an accent colour that suits the drawing (default `#e29d5f`; vary it across the batch). Then:

```bash
venv\Scripts\python render_blog_graphics.py batch\<slug>.svg --prefix "How to get more " --highlight "Google reviews" --suffix " for your business" --accent "#e8a417" --social batch\<slug>-social.png --cover batch\<slug>-cover.png
```

It renders the 1080×1080 social post and the 1920×1080 website cover with the logo, the drawing and the title in Anton. If it says the title doesn't fit, shorten the graphic's wording (the blog title can stay longer). Look at both PNGs before moving on; redraw the SVG if anything looks off.

### Step 5 — Publish to the website

```bash
venv\Scripts\python blog_publish.py batch\<slug>.md batch\<slug>-cover.png
```

Pushes straight to the landing page's `main`, which is live.

### Step 6 — Schedule

```bash
venv\Scripts\python meta_post.py batch\<slug>-social.png <slug> --caption-file batch\<slug>.caption.txt --type blog --date <YYYY-MM-DD>
venv\Scripts\python -u linkedin_post.py batch\<slug>-social.png <slug> --caption-file batch\<slug>.caption.txt --type blog --date <YYYY-MM-DD>
```

`meta_post.py` exit codes:
- **3** — Meta login expired: skip Meta for the rest of the batch, carry on with the other platforms, and tell Sean to run `setup_meta_browser.py`.
- **4** — no "Your post is scheduled" confirmation, and the post wasn't found in Meta's Scheduled list for every account (the message says which ones have it): look at Meta Business Suite's Planner before retrying. Never re-run blindly — that risks a duplicate post.
- **5** — date beyond Meta's 29-day window (nothing was posted): `venv\Scripts\python meta_pending.py add <slug> <date> batch\<slug>-social.png batch\<slug>.caption.txt` and carry on. The 15th's run schedules it.

After scheduling, Meta shows a "Boost" upsell; the script clicks **Maybe later**. Never boost.

`linkedin_post.py` sometimes times out loading the page (`Page.goto: Timeout`) before doing anything; retry once.

**Google Business Profile** — via Claude in Chrome (Sean's own Chrome, already signed in). Use the direct page: on Google Search the form is inside a frame the tools can't read.
1. `tabs_context_mcp`, then open `https://www.google.com/local/business/5690101364740487744/promote/updates` and click **Add post**. Keep **Update** selected.
2. Use `find` for the refs: Description textbox, the file input, the "Schedule post" switch, "Add link fields" (+ Button).
3. **Description**: `form_input` the GBP text from Step 2.
4. **Image**: `file_upload` `batch\<slug>-social.png` (full path) onto the file input.
5. Switch on **Schedule post**. **Date**: click it, type `MM/DD/YYYY` (US order — e.g. `11/10/2026` is 10 November), press Tab. **Time**: open it, `find` the "10:00 AM" option, scroll to it, click.
6. **+ Button** → the "None" dropdown → **Learn more** → click "Link for your button" and type `https://schuahsolutions.com/blogs/<slug>`.
7. Screenshot and check date, time, image and link, then **Post**.
8. A **Copy post** screen follows, listing Sean's *clients'* profiles. **Always click Skip.** Never tick any of them.
9. The posts list should show the post as "Scheduled <date>" (briefly "Pending" while Google reviews it). Close the tab.

If the Chrome extension isn't connected, start Chrome (`start chrome`), wait, and retry once. If it still fails, skip GBP and put the copy-paste text and link in the report.

### Step 7 — Testimonial refill check, archive and clean up

**Every run (1st and 15th), even when nothing else was scheduled.** If the planner's `testimonial_refill_needed` is true (the last scheduled testimonial, `testimonials_until`, is less than ~2 weeks away, so it would run out before the next run), add this reminder:

```
Schuah Solutions testimonials need refilling — the last one is scheduled for Thu <D Month YYYY>. Send Claude new WhatsApp screenshots before then to keep Thursdays going.
```

(If nothing is scheduled at all, say "no testimonials are scheduled" instead.) Testimonials don't pause the month — this is only a reminder.

**Notion reminders** (these two, and any other reminder a run leaves for Sean; his global rule):
- Fetch the To-do List page first. Add the reminder as an unticked to-do nested inside the **\[Claude\]** item under `## Next`, matching the indentation of the items there.
- Change nothing else on the page. Never tick or remove anything, including earlier reminders; Sean ticks them. If an unticked reminder on the same subject is already inside **\[Claude\]**, update its text instead of adding a second one. The one other edit a run makes is ticking a scheduled portfolio URL (Portfolio Batch, Source).
- If a reminder has stopped applying (enough sites or testimonials now), leave it and say so in the report.
- Say in the report that it was added and what it says. If the Notion connector is unavailable, say so and put the reminder in the report; don't assume it was saved.
- No NDA client names or data; use a generic description.

Then copy each `batch\<slug>-social.png` to `C:\Users\schuah\Downloads\<slug>.png` and empty `batch\`.

### Step 8 — Report

Two tables. Blogs: Tuesday, title, blog URL, and done/failed for website, Facebook+Instagram, LinkedIn, GBP. Portfolios: Wednesday, business, URL, category, website (added / already there), Facebook+Instagram, LinkedIn, Notion ticked. Then how many unticked Notion URLs are left, testimonials scheduled until when, the text of any Notion reminder added or updated, any reminder that no longer applies, and anything Sean has to do (expired login, a post to check). No other summary.

---

## Blog Publishing Workflow (manual — when the user sends a blog)

The user sends only the blog markdown content. Claude handles everything else automatically.

### Step 1 — Export images from Canva (Claude does this via MCP)

Two Canva designs are always kept up to date — page 1 of each is always the latest blog:

| Design            | Canva ID      | Purpose                                     |
| ----------------- | ------------- | ------------------------------------------- |
| Blog Cover Image  | `DAGeyipWBWU` | Converted to WEBP for the website           |
| Social Media Post | `DAGal3LsJUo` | Posted to Facebook, Instagram, and LinkedIn |

Export page 1 of both as PNG using the Canva MCP `export-design` tool, then download each to the tools folder:

- `C:\Code\Python-MetaPostingTools\blog-cover.png`
- `C:\Code\Python-MetaPostingTools\social-post.png`

Before deleting, copy `social-post.png` to Downloads as a named archive:
```bash
cp "C:\Code\Python-MetaPostingTools\social-post.png" "C:\Users\schuah\Downloads\<slug>.png"
```
Then delete both files.

### Step 2 — Save the blog markdown to a temp file

Write the markdown content the user provided to `C:\Code\Python-MetaPostingTools\blog.md`. Delete after done.

### Step 3 — Run blog_publish.py

```bash
cd "C:\Code\Python-MetaPostingTools"
venv\Scripts\activate
python blog_publish.py "C:\Code\Python-MetaPostingTools\blog.md" "C:\Code\Python-MetaPostingTools\blog-cover.png"
```

### Step 4 — Run meta_post.py (Meta: Facebook + Instagram)

Write the social media caption to `caption.txt`, then:

```bash
# Blog post (schedules Tuesday, appends blog link automatically)
python meta_post.py "C:\Code\Python-MetaPostingTools\social-post.png" <slug> --caption-file caption.txt --type blog
```

**Important:** `--type` is required — there is no default. Omitting it will error. Always pass it explicitly.

### Step 4b — Run linkedin_post.py

```bash
python -u linkedin_post.py "C:\Code\Python-MetaPostingTools\social-post.png" <slug> --caption-file caption.txt --type blog
```

Both schedule for the coming Tuesday at 10:00 AM MYT.

### Step 5 — Output GBP reminder

Immediately after all scripts finish, output this reminder with ready-to-copy content (do not wait for the PR to be merged):

---

**Google Business Profile — Post manually**

**Image:** `C:\Code\Python-MetaPostingTools\social-post.png`

**Description:**

```
<full caption text with last CTA line replaced: "Read it now by clicking on the "Learn more" button">
```

**Button:** Learn more →

```
https://schuahsolutions.com/blogs/<slug>
```

---

Once GBP API access is approved, this step will be automated via `gbp_post.py`.

### Step 6 — After user merges the PR, sync the worktree branch

```bash
git fetch origin main && git merge origin/main --no-edit && git push origin HEAD:<branch-name>
```

### Blog markdown format

```yaml
---
title: "Post Title"
description: "Short description for meta and card preview"
slug: "post-slug"
date: "DD MONTH YYYY"
---
Content here...
```

## PR Workflow

Claude Code works on a worktree branch (`claude/<session-id>`). The standard flow:

1. Make changes on the worktree branch
2. Commit and push: `git push origin HEAD:<branch-name>`
3. Create PR with `gh pr create --base main`
4. User merges on GitHub
5. After merge, sync the worktree branch (Step 6 above)

`gh` CLI is installed at `C:\Program Files\GitHub CLI\gh.exe` (not in PATH — use full path or fix PATH).

Branch protection on `main` requires all changes go through PRs — do not push directly to `main`.

---

## Key implementation details

**`blog_convert.py`** — TARGET_DIR is hardcoded to the main landing page path. Use `--target` to override for worktree branches. Default quality is 82; use `--force` to overwrite an existing slug.

**`meta_post.py`** — Launches real Chrome on `sessions/chrome_profile_meta` (debug port 9223), drives it over CDP, and closes it through CDP so refreshed cookies are saved back to the profile (the old `storage_state` snapshot went stale within a week). Exits 3 if the login has expired, 4 if Meta didn't confirm the schedule. When the "Your post is scheduled" message doesn't appear, it looks for the caption, date and time in Meta's Scheduled list and only exits 4 if the post isn't there on every account it was meant for. Schedule date comes from `scheduling.py` (see above). Blog posts auto-append the blog link (`https://schuahsolutions.com/blogs/<slug>`); testimonial and portfolio posts use the caption as-is. Both Facebook and Instagram date/time inputs are filled — Meta Business Suite renders two sets of scheduling fields.

Key selector details for Meta Business Suite (discovered through runtime debugging — may break if Meta changes their UI):

- File upload: `expect_file_chooser()` triggered by the upload button. Meta keeps renaming it ("Add photo/video", "Add Photo", ...), so the script tries every label in `PHOTO_BUTTON_NAMES` and prints the page's buttons if none match — add the new label there.
- Caption field: `get_by_label("Text")`
- Schedule toggle: `get_by_text("Set date and time")`
- Date inputs: `input[placeholder="dd/mm/yyyy"]` — two instances (FB + IG)
- Time inputs: `aria-label="hours"` and `aria-label="minutes"` — must use `press_sequentially()`, not `fill()`
- Composer: opened directly at `/latest/composer/?asset_id=<page>` (the home page's "Create Post" control changed from a button to a link in Dec 2026 and broke the old click). Login expiry is detected by a redirect to a login page.
- `--instagram-only` unticks the Facebook Page in the composer's "Post to" menu; `--now` publishes instead of scheduling; `--dry-run` fills everything, saves `meta_debug.png` and stops before Publish/Schedule. Used to repost on Instagram only when a missed post breaks the Instagram grid (Facebook has no grid, so it keeps its copy).
- Meta Business Suite cannot delete Instagram posts (its menu only offers "Reshare to story" and "Copy Post ID"); Sean deletes or archives them in the Instagram app.

**`linkedin_post.py`** — Opens the Schuah Solutions company admin composer directly (`/company/99303319/admin/page-posts/published/?share=true`) so no identity switching is needed. Uses Playwright + CDP `Input.dispatchMouseEvent` to bypass LinkedIn's `interop-outlet` shadow DOM, which blocks normal Playwright clicks. Scheduling works by clicking the calendar day cell (paging forward with the calendar's "next month" button when the date is in a later month) and using `scrollIntoView()` on the time dropdown option. If the day can't be found it exits with an error instead of scheduling on the wrong date. Runs on installed Chrome (`channel="chrome"`), because Playwright's own headed Chromium failed to start on this PC. Requires `sessions/session_linkedin.json` — if missing or expired, run `setup_linkedin_browser.py` from a real terminal.

## Session refresh

If `meta_post.py` exits 3 (Meta login expired): run `python setup_meta_browser.py` from the venv, log in in the Chrome window it opens (Google sign-in works there), then close that window. Claude can run the script itself; only the login needs the user.

If `linkedin_post.py` fails with an auth error or redirects to the login page, the LinkedIn session has expired. Re-run `setup_linkedin_browser.py` from a terminal.
