"""Offline UI regressions. With Playwright and Chromium installed, run
`python tests/test_web.py` (or set BILI_CC_TEST_CHANNEL=chrome for local Chrome).
All requests, account data and clipboard operations stay in the test context.
"""

import os
from importlib.util import find_spec
from pathlib import Path
import unittest
from urllib.parse import unquote, urlsplit


WEB = Path(__file__).resolve().parents[1] / "web"
BV = "BV1BbKw6XEWq"
VIDEO = {"bvid": BV, "title": "预览样例", "part": "第二集", "page": 2,
         "url": f"https://www.bilibili.com/video/{BV}?p=2"}
ZH = {"id": "9812345678912345678", "label": "中文", "language": "ai-zh"}
EN = {"id": "2", "label": "English", "language": "en"}
RESULT = {"video": VIDEO, "tracks": [ZH, EN], "status": "ok", "selected": ZH["id"],
          "text": "第一行\n第二行", "srt": "1\n00:00:00,100 --> 00:00:01,000\n第一行\n"}
CSP = ("default-src 'self'; img-src 'self' data:; object-src 'none'; "
       "base-uri 'none'; frame-ancestors 'none'; form-action 'self'")


@unittest.skipUnless(find_spec("playwright"), "Optional browser tests require Playwright")
class WebTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from playwright.sync_api import sync_playwright

        playwright = sync_playwright().start()
        cls.addClassCleanup(playwright.stop)
        channel = os.environ.get("BILI_CC_TEST_CHANNEL")
        if not channel and not Path(playwright.chromium.executable_path).exists():
            raise unittest.SkipTest("Install Chromium or set BILI_CC_TEST_CHANNEL=chrome")
        cls.browser = playwright.chromium.launch(channel=channel)
        cls.addClassCleanup(cls.browser.close)

    def setUp(self):
        self.page = self.browser.new_page(reduced_motion="reduce", color_scheme="light")
        self.addCleanup(self.page.context.close)
        self.page.set_default_timeout(15000)
        self.errors = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.reply = RESULT
        self.poll = "expired"
        self.page.route("**/*", self.serve)
        self.page.add_init_script("""
            window.cspErrors = [];
            addEventListener("securitypolicyviolation", event => {
              window.cspErrors.push([event.violatedDirective, event.blockedURI]);
            });
            window.writes = [];
            let settled = 0;
            Object.defineProperty(navigator, "clipboard", {value: {
              async write([item]) {
                try {
                  const text = await (await item.getType("text/plain")).text();
                  if (window.delayCopy) await new Promise((_, reject) => {
                    window.deny = reject;
                    document.documentElement.dataset.waiting = "yes";
                  });
                  await this.writeText(text);
                } finally { document.documentElement.dataset.settled = ++settled; }
              },
              async writeText(text) {
                if (window.blockCopy) throw new Error("denied");
                window.writes.push(text);
              },
            }});
        """)
        self.page.goto(f"http://localhost/#video={BV}")
        self.page.wait_for_selector("#logout-button")

    def tearDown(self):
        self.assertEqual(self.errors, [])
        self.assertEqual(self.page.evaluate("cspErrors"), [])

    def serve(self, route):
        url = urlsplit(route.request.url)
        path = url.path
        if url.hostname != "localhost":
            self.errors.append(route.request.url)
            return route.abort()
        if path == "/":
            return route.fulfill(path=WEB / "index.html", headers={"Content-Security-Policy": CSP})
        if path.startswith("/static/"):
            asset = (WEB / unquote(path.removeprefix("/static/"))).resolve()
            if asset.is_relative_to(WEB) and asset.is_file():
                return route.fulfill(path=asset)
            self.errors.append(path)
            return route.abort()
        if path == "/api/extract":
            if self.reply is None:
                self.pending = route
                return
            return route.fulfill(json=self.reply)
        data = {
            "/api/session": {"signed_in": True},
            "/api/logout": {"signed_in": False},
            "/api/login/start": {"image": "/static/icon-192.png", "expires_in": 60, "url": "http://localhost/login"},
            "/api/login/poll": {"status": self.poll},
        }
        if path not in data:
            self.errors.append(path)
            return route.abort()
        route.fulfill(json=data[path])

    def test_network_error_and_home_link_keyboard_access(self):
        page = self.page
        page.route("**/api/extract", lambda route: route.abort("internetdisconnected"))
        page.click("#extract-button")
        page.wait_for_selector('#status[data-kind="error"]')
        self.assertIn("检查网络连接后重试", page.text_content("#status"))
        page.focus("#extract-button")
        page.keyboard.press("Tab")
        link = page.get_by_role("link", name="XiGua · Bili CC，返回个人主页", exact=True)
        self.assertTrue(link.evaluate('el => el.matches(":focus-visible")'))
        self.assertEqual(link.get_attribute("href"), "https://home.dyxiguajun.dpdns.org/")

    def assert_viewport_fits(self, width):
        # Classic scrollbars reserve a stable gutter even before the page scrolls.
        viewport, available, content = self.page.evaluate("""() => {
            const root = document.documentElement;
            return [innerWidth, Math.round(root.getBoundingClientRect().width), root.scrollWidth];
        }""")
        self.assertEqual(viewport, width)
        self.assertEqual(content, available)

    def filtered_elements(self):
        return self.page.evaluate("""[...document.querySelectorAll('body, body *')]
            .filter(el => el.getClientRects().length && getComputedStyle(el).visibility === 'visible'
                && getComputedStyle(el).backdropFilter !== 'none')
            .map(el => el.id || el.tagName)""")

    def test_drawer_theme_sync_and_slash_shortcut(self):
        page = self.page
        self.assertTrue(page.is_hidden('#theme'))
        page.focus('#extract-button')
        page.keyboard.press('Control+/')
        self.assertEqual(page.evaluate('document.activeElement.id'), 'extract-button')
        page.keyboard.press('/')
        self.assertEqual(page.evaluate('document.activeElement.id'), 'video-url')
        self.assertEqual(page.input_value('#video-url'), BV)
        page.keyboard.press('End')
        page.keyboard.press('/')
        self.assertEqual(page.input_value('#video-url'), BV + '/')
        page.click('[data-xg-settings-slot] .xg-settings-toggle')
        page.wait_for_selector('#xg-settings[open]')
        page.focus('.xg-drawer-close')
        self.assertTrue(page.evaluate("""document.activeElement.dispatchEvent(new KeyboardEvent(
            'keydown', {key: '/', bubbles: true, cancelable: true}))"""))
        for mode, legacy in [('dark', 'dark'), ('auto', 'system'), ('light', 'light')]:
            page.click(f'.xg-seg label:has(input[value="{mode}"])')
            self.assertEqual(page.input_value('#theme'), legacy)
            self.assertEqual(page.get_attribute('html', 'data-theme'), legacy)
            self.assertEqual(page.evaluate('xiguaShell.getTheme()'), mode)
        page.click('[data-xg-glass-switch]')
        page.keyboard.press('Escape')
        page.wait_for_selector('#xg-settings', state='hidden')
        self.assertEqual(self.filtered_elements(), ['xg-nav'])
        page.select_option('#theme', 'dark', force=True)
        self.assertTrue(page.is_checked('.xg-seg input[value="dark"]'))

    def test_capsules_and_visible_targets(self):
        page = self.page
        self.assertTrue(page.is_hidden('.output-actions'))
        self.assertEqual(page.locator('footer a').first.inner_text(), 'XiGua · Bili CC')
        page.click('#extract-button')
        page.wait_for_selector('#subtitle')
        self.assertEqual(page.get_attribute('#video-details', 'data-open'), 'true')
        self.assertEqual(page.locator('.toolbar .output-actions').count(), 0)
        for width in (1350, 390, 320, 319):
            with self.subTest(width=width):
                page.set_viewport_size({'width': width, 'height': 780})
                field, clear, submit, actions, copy, save = [
                    page.locator(selector).bounding_box() for selector in
                    ('#video-url', '#clear-button', '#extract-button', '.output-actions', '#copy-button', '#srt-button')]
                self.assertEqual(field['height'], 52)
                self.assertEqual(clear['height'], 44)
                self.assertEqual(clear['y'] - field['y'], 4)
                self.assertEqual(field['x'] + field['width'] - clear['x'] - clear['width'], 4)
                self.assertEqual(submit['width'], field['width'])
                self.assertEqual(submit['y'] - field['y'] - field['height'], 12)
                self.assertGreaterEqual(submit['height'], 48)
                self.assertAlmostEqual(copy['width'], save['width'], delta=.02)
                self.assertEqual(copy['height'], save['height'])
                self.assertEqual(copy['x'], actions['x'])
                self.assertAlmostEqual(save['x'] + save['width'], actions['x'] + actions['width'], delta=.02)
                self.assertEqual(copy['y'] == save['y'], width >= 320)
                self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), width)
                small = page.locator('button:visible, select:visible, a[href]:visible, textarea:visible').evaluate_all(
                    """els => els.filter(el => Math.min(el.offsetHeight, el.offsetWidth) < 44)
                        .map(el => el.id || el.outerHTML)""")
                self.assertEqual(small, [])
        page.fill('#video-url', '分享文案\n' + BV + '\n第三行')
        self.assertGreater(page.locator('#video-url').bounding_box()['height'], 52)
        self.assertEqual(page.eval_on_selector('#video-url', 'el => getComputedStyle(el).borderRadius'), '26px')
        self.assertEqual(page.eval_on_selector('#clear-button', 'el => getComputedStyle(el).borderRadius'), '22px')

    def test_shared_navigation_and_glass_do_not_move_the_workspace(self):
        page = self.page
        self.assertEqual(page.locator('#xg-nav a').count(), 5)
        self.assertEqual(page.locator('#xg-nav a[aria-current="page"]').get_attribute("data-xg-link"), "bili")
        self.assertIsNone(page.get_attribute('html', 'data-liquid-glass'))
        self.assertFalse(page.evaluate("performance.getEntriesByType('resource').some(r => r.name.includes('/lens.js'))"))
        for width in (1350, 390, 320):
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": 640})
                self.assertEqual(self.filtered_elements(), [])
                nav = page.locator('#xg-nav').bounding_box()
                form = page.locator('#extract-form').bounding_box()
                self.assertGreater(page.locator('h1').bounding_box()['y'], nav['y'] + nav['height'])
                page.evaluate('''() => {
                  localStorage.setItem('xigua-liquid-glass', 'true');
                  window.dispatchEvent(new StorageEvent('storage', {key: 'xigua-liquid-glass'}));
                }''')
                for theme in ('dark', 'light'):
                    page.select_option('#theme', theme, force=True)
                    page.wait_for_selector(f'html[data-liquid-glass="{theme}"]', state='attached')
                    self.assertEqual(self.filtered_elements(), ['xg-nav'])
                    self.assertEqual(page.locator('#xg-nav').bounding_box(), nav)
                    self.assertEqual(page.locator('#extract-form').bounding_box(), form)
                    self.assert_viewport_fits(width)
                    self.assertEqual(page.eval_on_selector('.panel', 'el => getComputedStyle(el).backdropFilter'), 'none')
                page.evaluate('''() => {
                  localStorage.removeItem('xigua-liquid-glass');
                  window.dispatchEvent(new StorageEvent('storage', {key: 'xigua-liquid-glass'}));
                }''')
                self.assertIsNone(page.get_attribute('html', 'data-liquid-glass'))

    def test_input_and_paste_are_local_until_explicit_submit(self):
        page = self.page
        requests = []
        page.on('request', lambda req: requests.append(req.url) if '/api/' in req.url else None)
        page.evaluate('''() => {
          window.reads = 0;
          navigator.clipboard.readText = async () => { reads++; return '  分享 https://b23.tv/abc  '; };
          window.outputChanges = 0;
          new MutationObserver(records => { outputChanges += records.length; })
            .observe(document.querySelector('.output'), {childList:true, subtree:true, attributes:true});
        }''')
        page.click('#clear-button')
        page.locator('#video-url').press_sequentially('BV123')
        page.press('#video-url', 'Enter')
        self.assertEqual(page.get_attribute('#video-url', 'aria-invalid'), 'true')
        self.assertEqual(page.evaluate('[reads, outputChanges]'), [0, 0])
        page.click('#clear-button')
        page.click('#paste-button')
        self.assertEqual(page.input_value('#video-url'), '分享 https://b23.tv/abc')
        self.assertEqual(page.evaluate('reads'), 1)
        self.assertEqual(requests, [])
        page.keyboard.press('Enter')
        page.wait_for_selector('#subtitle')
        self.assertEqual(requests, ['http://localhost/api/extract'])
        page.click('#clear-button')
        page.evaluate('() => { navigator.clipboard.readText = async () => { throw Error("denied"); }; }')
        page.click('#paste-button')
        self.assertIn('手动粘贴', page.text_content('#status'))
        self.assertEqual(page.evaluate('document.activeElement.id'), 'video-url')

    def test_clear_cancels_extraction_and_invalidates_copy(self):
        page = self.page
        self.reply = None
        with page.expect_request('**/api/extract'):
            page.click('#extract-button')
        page.click('#clear-button')
        self.pending.fulfill(json=RESULT)
        page.wait_for_selector('html[data-settled="1"]')
        self.assertEqual(page.evaluate('writes'), [])
        self.assertEqual(page.input_value('#subtitle'), '')
        self.assertEqual(page.get_attribute('.output', 'aria-busy'), 'false')
        self.assertEqual(page.evaluate('document.activeElement.id'), 'video-url')
        self.assertTrue(page.is_enabled('#extract-button'))

    def test_long_preview_keeps_full_text_and_resets_on_track_change(self):
        page = self.page
        text = '\n'.join(['字幕测试与阅读'] * 1200)
        self.reply = {**RESULT, 'text': text}
        page.click('#extract-button')
        page.wait_for_selector('#copy-button[data-state="done"]')
        self.assertEqual(page.evaluate('writes'), [text])
        self.assertEqual(page.input_value('#subtitle'), text)
        self.assertEqual(page.text_content('#line-count'), '1200 行')
        font = 'el => getComputedStyle(el).fontFamily'
        self.assertNotIn('Noto Sans SC', page.eval_on_selector('#subtitle', font))
        page.evaluate('''() => {
          window.firstTrack = document.querySelector('#track option');
          document.querySelector('#subtitle').scrollTop = 400;
        }''')
        self.reply = {**RESULT, 'selected': EN['id'], 'text': 'Test\n' * 1000}
        page.select_option('#track', EN['id'])
        page.wait_for_selector('#subtitle')
        self.assertEqual(page.input_value('#subtitle'), self.reply['text'])
        self.assertEqual(page.eval_on_selector('#subtitle', 'el => el.scrollTop'), 0)
        self.assertTrue(page.evaluate("firstTrack === document.querySelector('#track option')"))
        self.reply = RESULT
        page.select_option('#track', ZH['id'])
        page.wait_for_selector('#subtitle')
        self.assertEqual(page.input_value('#subtitle'), RESULT['text'])
        self.assertIn('Noto Sans SC', page.eval_on_selector('#subtitle', font))

    def test_qr_polling_pauses_resumes_and_stops_on_close(self):
        page = self.page
        self.poll = 'waiting_confirm'
        polls = []
        page.on('request', lambda req: polls.append(req.url) if req.url.endswith('/login/poll') else None)
        page.clock.install()
        page.eval_on_selector('#qr-image', """img => {
            const decode = img.decode.bind(img);
            img.decode = async () => {
                await decode();
                await new Promise(resolve => { window.finishDecode = resolve; });
            };
        }""")
        page.click('#logout-button')
        page.click('#login-button')
        page.wait_for_function("() => typeof window.finishDecode === 'function'")
        self.assertEqual(page.get_attribute('#qr-reveal', 'data-open'), 'false')
        self.assertTrue(page.is_hidden('#qr-actions'))
        page.evaluate("finishDecode()")
        page.wait_for_selector('#qr-save')
        self.assertEqual(page.get_attribute('#qr-reveal', 'data-open'), 'true')
        self.assertTrue(page.eval_on_selector('#qr-image', 'img => img.complete && img.naturalWidth > 0'))
        page.evaluate('''() => {
          window.setHidden = value => {
            Object.defineProperty(document, 'hidden', {configurable: true, value});
            document.dispatchEvent(new Event('visibilitychange'));
          };
          setHidden(true);
        }''')
        page.clock.fast_forward(15000)
        self.assertEqual(polls, [])
        page.evaluate('setHidden(false)')
        page.clock.fast_forward(10)
        page.wait_for_selector('#login-status:has-text("已扫码")')
        page.keyboard.press('Escape')
        page.wait_for_selector('#login-dialog', state='hidden')
        page.clock.fast_forward(15000)
        self.assertEqual(len(polls), 1)
        self.assertIsNone(page.get_attribute('#qr-save', 'href'))
        self.assertIsNone(page.get_attribute('#qr-image', 'src'))

    def test_shared_art_fonts_rotation_and_fallback(self):
        page = self.page
        self.assertEqual(page.locator('link[href="/static/xigua-art/theme.css"]').count(), 1)
        self.assertEqual(page.locator('script[type="module"][src="/static/xigua-art/scene.js"]').count(), 1)
        image = page.locator("body > img.xigua-wallpaper")
        image.wait_for()
        credit = page.locator("footer [data-xigua-credit]")
        self.assertTrue(credit.is_visible())
        first = image.get_attribute("src")
        self.assertTrue(first.startswith("http://localhost/static/xigua-art/"))
        self.assertIn("credits.html#", credit.get_attribute("href"))
        self.assertGreater(image.evaluate("el => Number(getComputedStyle(el).opacity)"), 0)
        page.evaluate("document.fonts.ready")
        loaded = page.evaluate("[...document.fonts].filter(f => f.status === 'loaded').map(f => f.family)")
        self.assertIn("Inter", loaded)
        self.assertIn("Noto Sans SC", loaded)
        self.assertTrue(page.evaluate("""() => {
          const font = getComputedStyle(document.documentElement).fontFamily;
          return !!getComputedStyle(document.documentElement).getPropertyValue("--xigua-font-sans") &&
            [...document.querySelectorAll("textarea, select, button, h1")].every(el => getComputedStyle(el).fontFamily === font);
        }"""))
        self.assertEqual(page.evaluate("getComputedStyle(document.body).backgroundColor"), "rgba(0, 0, 0, 0)")
        page.reload()
        image.wait_for()
        self.assertNotEqual(first, image.get_attribute("src"))
        page.route("**/xigua-art/catalogue.json", lambda route: route.fulfill(status=503, json={}))
        page.reload(wait_until="networkidle")
        self.assertTrue(image.is_hidden())
        self.assertTrue(credit.is_hidden())
        self.assertNotEqual(page.evaluate("getComputedStyle(document.documentElement).backgroundColor"), "rgba(0, 0, 0, 0)")
        page.fill("#video-url", BV)
        page.click("#extract-button")
        page.wait_for_selector("#subtitle")

    def test_single_column_and_compact_placeholders(self):
        page = self.page
        for width, height in ((1440, 900), (390, 844), (320, 640)):
            with self.subTest(width=width):
                page.set_viewport_size({"width": width, "height": height})
                page.fill("#video-url", BV)
                self.assertLess(page.locator("#reader-placeholder").bounding_box()["height"], 150)
                self.assertLess(page.locator("#extract-form").bounding_box()["height"], 240)
                page.click("#extract-button")
                page.wait_for_selector('#status[data-kind="success"]')
                form = page.locator("#extract-form").bounding_box()
                output = page.locator(".output").bounding_box()
                self.assertGreater(output["y"], form["y"] + form["height"])
                self.assertEqual(form["x"], output["x"])
                self.assertEqual(form["width"], output["width"])
                self.assertLessEqual(page.evaluate("document.documentElement.scrollWidth"), width)
                self.assertEqual(page.eval_on_selector(".panel", "el => getComputedStyle(el).backdropFilter"), "none")

    def test_keyboard_validation_and_ime(self):
        page = self.page
        field = page.locator("#video-url")
        self.assertEqual(field.get_attribute("enterkeyhint"), "go")
        field.fill("")
        field.press("Enter")
        self.assertEqual(field.get_attribute("aria-invalid"), "true")
        self.assertEqual(page.get_attribute("#status", "data-kind"), "error")
        field.fill(BV)
        self.assertIsNone(field.get_attribute("aria-invalid"))
        field.press("End")
        field.press("Shift+Enter")
        self.assertEqual(field.input_value(), BV + "\n")
        self.assertTrue(field.evaluate("""el => el.dispatchEvent(new KeyboardEvent("keydown", {
          key: "Enter", isComposing: true, bubbles: true, cancelable: true,
        }))"""))
        self.assertTrue(page.is_hidden("#subtitle"))
        field.press("Enter")
        page.wait_for_selector('#copy-button[data-state="done"]')
        self.assertEqual(page.evaluate("writes"), [RESULT["text"]])

    def test_pending_clipboard_does_not_mix_languages(self):
        page = self.page
        page.evaluate("window.delayCopy = true")
        page.click("#extract-button")
        page.wait_for_selector("html[data-waiting]")
        page.evaluate("window.delayCopy = false")
        self.reply = {**RESULT, "selected": EN["id"], "text": "Hello", "srt": "English SRT"}
        page.focus("#track")
        with page.expect_request("**/api/extract") as request:
            page.select_option("#track", EN["id"])
        self.assertEqual(request.value.post_data_json, {"url": BV, "track": EN["id"]})
        page.wait_for_selector('#status[data-kind="success"]')
        page.evaluate("deny()")
        page.wait_for_selector('html[data-settled="2"]')
        self.assertEqual(page.evaluate("writes"), ["Hello"])
        self.assertEqual(page.input_value("#subtitle"), "Hello")
        self.assertEqual(page.evaluate("document.activeElement.id"), "track")
        self.assertEqual(page.get_attribute("#status", "data-kind"), "success")
        with page.expect_download() as download:
            page.click("#srt-button")
        self.assertEqual(download.value.suggested_filename, f"{BV}-P2-2.srt")
        self.assertEqual(download.value.path().read_text(), "English SRT")
        self.assertIn("已发起 SRT 下载", page.text_content("#copy-feedback"))

    def test_stagger_and_track_menu_stability(self):
        page = self.page
        page.emulate_media(reduced_motion="no-preference")
        page.goto("about:blank")
        page.goto(f"http://localhost/#video={BV}")
        rigs = page.locator('.shell [data-xg-slot] > [data-xg-rig]')
        self.assertEqual(rigs.evaluate_all('''els => els.map(el => {
            const style = getComputedStyle(el);
            return [style.animationName, Math.round(parseFloat(style.animationDelay)*1000), style.animationDuration];
        })'''), [['cc-rise', i * 24, '0.36s'] for i in range(5)])
        self.assertEqual(page.locator('.intro, .account, #extract-form, .output, footer').evaluate_all(
            "els => els.map(el => getComputedStyle(el).animationName)"), ['none'] * 5)
        page.evaluate("""document.querySelector('#video-details').addEventListener('transitionrun', e => {
            if (e.propertyName === 'grid-template-rows') window.titleRevealed = true;
        })""")
        page.click("#extract-button")
        page.wait_for_selector('#status[data-kind="success"]')
        page.wait_for_function("() => Boolean(window.titleRevealed)")
        page.evaluate("""Promise.all(document.getAnimations()
            .filter(animation => animation.effect.getTiming().iterations === 1)
            .map(animation => animation.finished.catch(() => {})))""")
        track = page.locator("#track")
        before = track.bounding_box()
        self.reply = None
        with page.expect_request("**/api/extract"):
            track.select_option(EN["id"])
        page.wait_for_selector("#track:disabled")
        self.assertAlmostEqual(track.bounding_box()["y"], before["y"], delta=1)
        self.pending.fulfill(json={**RESULT, "selected": EN["id"], "text": "Hello"})
        page.wait_for_selector("#track:enabled")
        self.assertEqual(page.input_value("#subtitle"), "Hello")

    def test_logout_invalidates_response_and_gesture_copy(self):
        self.reply = None
        page = self.page
        with page.expect_request("**/api/extract"):
            page.click("#extract-button")
        self.assertTrue(page.is_disabled("#extract-button"))
        self.assertEqual(page.get_attribute(".output", "aria-busy"), "true")
        page.click("#logout-button")
        page.wait_for_selector("#login-button")
        self.pending.fulfill(json=RESULT)
        page.wait_for_selector('html[data-settled="1"]')
        self.assertEqual(page.evaluate("writes"), [])
        self.assertEqual(page.input_value("#subtitle"), "")
        self.assertTrue(page.is_hidden("#video-details"))
        self.assertTrue(page.is_disabled("#copy-button"))
        self.assertEqual(page.get_attribute(".output", "aria-busy"), "false")
        self.assertIn("已退出", page.text_content("#status"))

    def test_empty_and_unavailable_tracks_preserve_choice_and_focus(self):
        page = self.page
        page.click("#extract-button")
        page.wait_for_selector("#subtitle")
        self.reply = {"status": "no_subtitle", "video": VIDEO, "tracks": [ZH, EN]}
        page.focus("#track")
        page.select_option("#track", EN["id"])
        page.wait_for_selector("#track:enabled")
        self.assertEqual(page.input_value("#track"), EN["id"])
        self.assertEqual(page.evaluate("document.activeElement.id"), "track")
        self.assertTrue(page.is_disabled("#srt-button"))
        self.reply = {"status": "track_unavailable", "video": VIDEO, "tracks": [EN]}
        page.select_option("#track", ZH["id"])
        page.wait_for_selector("#track:enabled")
        self.assertEqual(page.input_value("#track"), "")
        self.assertTrue(page.is_disabled("#track option:first-child"))
        self.reply = {**RESULT, "selected": EN["id"], "tracks": [EN], "text": "Hello"}
        page.select_option("#track", EN["id"])
        page.wait_for_selector("#track-label")
        self.assertEqual(page.text_content("#track-label"), EN["label"])
        self.assertTrue(page.is_hidden("#track"))

    def test_validation_and_denied_clipboard_fallback(self):
        page = self.page
        self.assertEqual(page.url, "http://localhost/")
        page.fill("#video-url", "   ")
        page.click("#extract-button")
        self.assertFalse(page.eval_on_selector("#video-url", "input => input.checkValidity()"))
        page.fill("#video-url", BV)
        page.evaluate("window.blockCopy = true")
        page.press("#video-url", "Enter")
        page.wait_for_selector("#subtitle")
        page.wait_for_selector('#copy-button[data-state="idle"]')
        self.assertIn("自动复制未成功", page.text_content("#status"))
        page.click("#copy-button")
        page.wait_for_selector("#copy-feedback:not(:empty)")
        selected = page.eval_on_selector("#subtitle", "s => s.value.slice(s.selectionStart, s.selectionEnd)")
        self.assertEqual(selected, RESULT["text"])
        page.click("#clear-button")
        self.assertEqual(page.evaluate("document.activeElement.id"), "video-url")
        self.assertEqual(page.input_value("#subtitle"), "")
        self.assertTrue(page.is_disabled("#copy-button"))

    def test_modal_focus_after_close_expire_refresh_and_sign_in(self):
        page = self.page
        page.clock.install()
        self.reply = {"status": "login_required", "tracks": [], "video": VIDEO}
        page.click("#extract-button")
        page.click("#reader-login")
        page.wait_for_selector("#qr-open")
        self.assertEqual(page.evaluate("document.activeElement.id"), "close-login")
        page.keyboard.press("Escape")
        page.wait_for_selector("#login-dialog", state="hidden")
        self.assertEqual(page.evaluate("document.activeElement.id"), "reader-login")
        page.click("#reader-login")
        page.wait_for_selector("#qr-save")
        page.focus("#qr-save")
        self.assertEqual(page.evaluate("document.activeElement.id"), "qr-save")
        page.clock.fast_forward(2500)
        page.wait_for_selector("#qr-refresh")
        self.assertEqual(page.evaluate("document.activeElement.id"), "qr-refresh")
        self.poll = "signed_in"
        page.click("#qr-refresh")
        page.wait_for_selector("#qr-open")
        self.assertEqual(page.evaluate("document.activeElement.id"), "close-login")
        page.clock.fast_forward(2500)
        page.wait_for_selector("#logout-button")
        self.assertTrue(page.is_hidden("#reader-login"))
        self.assertEqual(page.evaluate("document.activeElement.id"), "extract-button")

    def test_mobile_theme_and_reduced_motion(self):
        page = self.page
        page.set_viewport_size({"width": 320, "height": 600})
        page.select_option("#theme", "dark", force=True)
        page.reload()
        self.assertEqual(page.input_value("#theme"), "dark")
        self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).colorScheme"), "dark")
        page.select_option("#theme", "system", force=True)
        page.emulate_media(color_scheme="dark")
        page.wait_for_selector('meta[name="theme-color"][content="#101010"]', state="attached")
        page.select_option("#theme", "light", force=True)
        self.assertEqual(page.evaluate("getComputedStyle(document.documentElement).colorScheme"), "light")
        self.reply = {**RESULT, "video": {**VIDEO, "title": "x" * 500, "part": "y" * 300}}
        page.fill("#video-url", BV)
        page.click("#extract-button")
        page.wait_for_selector("#subtitle")
        self.assert_viewport_fits(320)
        self.assertEqual(page.evaluate("document.getAnimations().length"), 0)
        self.assertEqual(page.get_attribute("#video-title", "href"), VIDEO["url"])
        for target in (".xg-settings-toggle", "#track", "#video-title", "#copy-button", "#extract-button"):
            box = page.locator(target).bounding_box()
            self.assertGreaterEqual(min(box["width"], box["height"]), 44, target)


if __name__ == "__main__":
    unittest.main()
