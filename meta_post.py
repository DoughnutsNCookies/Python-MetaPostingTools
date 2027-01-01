import argparse
import os
import subprocess
import sys
import time
import urllib.request
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeout
from dotenv import load_dotenv

from scheduling import add_schedule_args, target_datetime

load_dotenv()

CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
# A real Chrome profile (logged in once by hand) keeps Meta's rotating cookies fresh;
# the old storage_state snapshot went stale within about a week.
PROFILE_DIR = Path(r"C:\Code\Python-MetaPostingTools\sessions\chrome_profile_meta")
CDP_PORT = 9223
EXIT_LOGIN_EXPIRED = 3
EXIT_NOT_CONFIRMED = 4
EXIT_DATE_REFUSED = 5
PAGE_ID = os.getenv("META_PAGE_ID", "202884486244813")
BLOG_BASE_URL = "https://schuahsolutions.com/blogs"
# Meta has shipped all of these labels for the upload button at different times.
PHOTO_BUTTON_NAMES = ["Add photo/video", "Add Photo", "Add photo", "Photo/video", "Photo"]
# How the Scheduled list names each account.
ACCOUNT_LABELS = {"Schuah Solutions": "Facebook", "schuahsolutions": "Instagram"}


@contextmanager
def meta_chrome():
    """Launch real Chrome on the Meta profile, yield a Playwright browser, then close Chrome cleanly."""
    proc = subprocess.Popen([
        CHROME_EXE, f"--remote-debugging-port={CDP_PORT}", f"--user-data-dir={PROFILE_DIR}",
        "--no-first-run", "--no-default-browser-check", "--window-size=1280,900", "about:blank",
    ])
    endpoint = f"http://127.0.0.1:{CDP_PORT}"
    for _ in range(30):
        try:
            urllib.request.urlopen(f"{endpoint}/json/version", timeout=1)
            break
        except OSError:
            time.sleep(1)
    else:
        proc.kill()
        sys.exit("ERROR: Chrome did not start. Close any Chrome window that is using the Meta profile and retry.")
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp(endpoint)
        try:
            yield browser
        finally:
            # Closing through CDP lets Chrome write its refreshed cookies back to the profile.
            browser.new_browser_cdp_session().send("Browser.close")
    proc.wait(timeout=15)


def instagram_only(page):
    """Untick the Facebook Page in the composer's "Post to" menu, leaving only Instagram."""
    menu = page.get_by_text(" and schuahsolutions").first
    menu.click()
    page.wait_for_timeout(1500)
    page.get_by_role("option", name="Schuah Solutions", exact=True).first.click()
    page.wait_for_timeout(1000)
    page.keyboard.press("Escape")
    page.wait_for_timeout(1000)
    if page.get_by_text(" and schuahsolutions").count():
        page.screenshot(path=str(Path(__file__).with_name("meta_debug.png")))
        raise RuntimeError("Facebook is still selected in 'Post to'. See meta_debug.png.")


def scheduled_accounts(page, caption: str, scheduled_dt: datetime) -> set:
    """Which accounts ("Facebook", "Instagram") have this caption in Meta's Scheduled list at this date and time."""
    start = " ".join(caption.split())[:80]
    when = f"{scheduled_dt.day} {scheduled_dt.strftime('%B %H:%M')}"  # as listed, e.g. "7 January 10:00"
    page.goto(f"https://business.facebook.com/latest/posts/scheduled_posts?asset_id={PAGE_ID}", timeout=90000)
    rows = page.get_by_role("row")
    try:
        rows.nth(1).wait_for(timeout=30000)  # row 0 is the header
    except PlaywrightTimeout:
        return set()
    found, seen, idle = set(), set(), 0
    # The list loads about 10 rows at a time; scroll until nothing new appears.
    while idle < 3 and len(found) < 2:
        texts = rows.all_inner_texts()
        idle = 0 if set(texts) - seen else idle + 1
        seen.update(texts)
        for text in texts:
            lines = [line.strip() for line in text.splitlines()]
            if " ".join(text.split()).startswith(start) and when in lines:
                found.update(name for label, name in ACCOUNT_LABELS.items() if label in lines)
        rows.last.scroll_into_view_if_needed()
        page.wait_for_timeout(1500)
    return found


def schedule_post(image_path: Path, caption: str, slug: str, post_type: str, scheduled_dt: datetime,
                  ig_only: bool = False, now: bool = False, dry_run: bool = False):
    where = "Instagram only" if ig_only else "Facebook and Instagram"
    when = "now" if now else scheduled_dt.strftime('%A, %d %B %Y at %I:%M %p MYT')
    print(f"\n  Posting to {where}, {when}\n")

    with meta_chrome() as browser:
        page = browser.contexts[0].new_page()

        print("  Opening post composer...")
        # Straight to the composer: the home page's "Create post" control keeps changing.
        page.goto(f"https://business.facebook.com/latest/composer/?asset_id={PAGE_ID}", timeout=90000)

        # The composer sometimes takes a while to open; keep looking for the upload button.
        upload = None
        for _ in range(45):
            upload = next((b for name in PHOTO_BUTTON_NAMES
                           if (b := page.get_by_role("button", name=name, exact=True)).count()), None)
            if upload or "login" in page.url:
                break
            page.wait_for_timeout(1000)
        if not upload and ("login" in page.url or page.get_by_role("button", name="Log in").count()):
            print("\n  ERROR: Meta login has expired. Run setup_meta_browser.py, log in, close that window, then retry.\n")
            sys.exit(EXIT_LOGIN_EXPIRED)

        if ig_only:
            print("  Posting to Instagram only...")
            instagram_only(page)

        print("  Uploading image...")
        if upload:
            with page.expect_file_chooser() as fc_info:
                upload.first.click(timeout=5000)
            fc_info.value.set_files(str(image_path))
        else:
            labels = [b.get_attribute("aria-label") or (b.text_content() or "")[:40]
                      for b in page.get_by_role("button").all()[:40]]
            print("  Buttons on page:", labels)
            raise RuntimeError("Could not find the photo upload button")
        page.wait_for_timeout(3000)

        print("  Entering caption...")
        if post_type == "blog" and slug:
            blog_link = f"{BLOG_BASE_URL}/{slug}"
            full_caption = caption if blog_link in caption else f"{caption}\n\n{blog_link}"
        else:
            full_caption = caption
        composer = page.get_by_label("Text")
        composer.click()
        composer.fill(full_caption)
        page.wait_for_timeout(1000)

        debug_shot = str(Path(__file__).with_name("meta_debug.png"))
        if now:
            if dry_run:
                page.screenshot(path=debug_shot)
                print(f"\n  Dry run: stopped before Publish. See {debug_shot}.\n")
                return
            print("  Publishing now...")
            page.get_by_role("button", name="Publish", exact=True).first.click()
            # Meta leaves the composer once the post is published.
            for _ in range(60):
                if "/composer" not in page.url:
                    break
                page.wait_for_timeout(1000)
            else:
                page.screenshot(path=debug_shot)
                print("\n  ERROR: Meta did not confirm the post. See meta_debug.png and check the published posts before retrying.\n")
                sys.exit(EXIT_NOT_CONFIRMED)
            print(f"\n  Done. Post published to {where}.\n")
            return

        print("  Setting schedule...")
        page.get_by_text("Set date and time").click()
        page.wait_for_timeout(1500)

        # Date: dd/mm/yyyy format, one set of fields per channel (Facebook + Instagram, or just one)
        date_str = scheduled_dt.strftime("%d/%m/%Y")
        hour_str = str(scheduled_dt.hour)
        minute_str = f"{scheduled_dt.minute:02d}"

        date_inputs = page.locator('input[placeholder="dd/mm/yyyy"]')
        for i in range(date_inputs.count()):
            date_inputs.nth(i).click(click_count=3)
            date_inputs.nth(i).fill(date_str)

        hour_inputs = page.get_by_label("hours")
        for i in range(hour_inputs.count()):
            hour_inputs.nth(i).click(click_count=3)
            hour_inputs.nth(i).press_sequentially(hour_str, delay=50)

        minute_inputs = page.get_by_label("minutes")
        for i in range(minute_inputs.count()):
            minute_inputs.nth(i).click(click_count=3)
            minute_inputs.nth(i).press_sequentially(minute_str, delay=50)

        page.wait_for_timeout(1000)
        if dry_run:
            page.screenshot(path=debug_shot)
            print(f"\n  Dry run: stopped before Schedule. See {debug_shot}.\n")
            return

        schedule_btn = page.get_by_role("button", name="Schedule", exact=True).first
        if schedule_btn.get_attribute("aria-disabled") == "true":
            page.screenshot(path=str(Path(__file__).with_name("meta_debug.png")))
            print("\n  ERROR: Meta won't let this date be scheduled (Schedule button disabled). See meta_debug.png.\n")
            sys.exit(EXIT_DATE_REFUSED)
        schedule_btn.click()
        try:
            page.get_by_text("Your post is scheduled").first.wait_for(timeout=20000)
        except PlaywrightTimeout:
            # Meta sometimes goes straight to the Planner without the message, so look for the post itself.
            page.screenshot(path=debug_shot)
            print("  No confirmation message. Checking Meta's Scheduled list...")
            wanted = {"Instagram"} if ig_only else {"Facebook", "Instagram"}
            found = set()
            for _ in range(3):  # a new post can take a moment to be listed
                found = scheduled_accounts(page, full_caption, scheduled_dt)
                if wanted <= found:
                    break
                page.wait_for_timeout(5000)
            else:
                print(f"\n  ERROR: Meta did not confirm the schedule. Scheduled list has it on: "
                      f"{', '.join(sorted(found)) or 'neither account'}. See meta_debug.png and check the Planner before retrying.\n")
                sys.exit(EXIT_NOT_CONFIRMED)
            print("  Found it in the Scheduled list.")
        # The confirmation comes with a "Boost" upsell; dismiss it without boosting.
        later = page.get_by_role("button", name="Maybe later")
        if later.count():
            later.first.click()
            page.wait_for_timeout(1500)
        print(f"\n  Done. Post scheduled for {where}.\n")


def main():
    parser = argparse.ArgumentParser(description="Schedule a post to Facebook and Instagram via Meta Business Suite.")
    parser.add_argument("image", help="Path to the image file (PNG/JPG)")
    parser.add_argument("slug", nargs="?", default="", help="Blog slug (e.g. my-blog-post) — required for blog type")
    parser.add_argument("--caption-file", required=True, help="Path to a .txt file containing the caption")
    add_schedule_args(parser)
    parser.add_argument("--instagram-only", action="store_true",
                        help="Post to Instagram only (e.g. reposting to fix the Instagram grid; Facebook has no grid)")
    parser.add_argument("--now", action="store_true", help="Publish immediately instead of scheduling")
    parser.add_argument("--dry-run", action="store_true",
                        help="Fill everything in, screenshot to meta_debug.png, and stop before Publish/Schedule")
    args = parser.parse_args()

    image_path = Path(args.image)
    if not image_path.exists():
        print(f"ERROR: Image not found: {image_path}")
        sys.exit(1)

    if args.post_type == "blog" and not args.slug:
        print("ERROR: slug is required for blog posts.")
        sys.exit(1)

    caption_path = Path(args.caption_file)
    if not caption_path.exists():
        print(f"ERROR: Caption file not found: {caption_path}")
        sys.exit(1)

    caption = caption_path.read_text(encoding="utf-8").strip()
    scheduled_dt = target_datetime(args.post_type, args.weekday, args.week, args.on_date)
    schedule_post(image_path, caption, args.slug, args.post_type, scheduled_dt,
                  ig_only=args.instagram_only, now=args.now, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
