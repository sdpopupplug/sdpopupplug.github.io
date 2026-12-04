import asyncio, pathlib, sys
from playwright.async_api import async_playwright
url = sys.argv[1]; tag = sys.argv[2] if len(sys.argv)>2 else "after"
out = pathlib.Path("/workspace/sd-popup-site/screenshots-preview")
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        ctx = await b.new_context(viewport={"width":390,"height":844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = await ctx.new_page(); errs=[]
        pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
        await pg.goto(url, wait_until="networkidle")
        await pg.screenshot(path=str(out/f"{tag}-phone-top.png"))
        print("scrollWidth", await pg.evaluate("document.documentElement.scrollWidth"), "errors", errs)
        print("chips:", await pg.evaluate("[...document.querySelectorAll('.chip')].map(c=>c.textContent+(c.hidden?'(hidden)':''))"))
        for f in ["weekend","free","cat:Food","cat:Family","cat:Wellness","all"]:
            await pg.click(f'.chip[data-f="{f}"]')
            print(f, await pg.evaluate("[...document.querySelectorAll('.card[data-end]:not([hidden])')].map(c=>c.querySelector('h3').textContent.slice(0,28))"))
        await pg.click('.chip[data-f="weekend"]'); await pg.evaluate("document.getElementById('events').scrollIntoView({behavior:'instant'})"); await pg.wait_for_timeout(300)
        await pg.screenshot(path=str(out/f"{tag}-phone-filter-weekend.png"))
        await pg.click('.chip[data-f="all"]')
        await pg.evaluate("document.querySelector('#e-ascendkemet-city-heights-farmers-market').scrollIntoView({behavior:'instant'})"); 
        await pg.click('#e-ascendkemet-city-heights-farmers-market .cal summary'); await pg.wait_for_timeout(600)
        await pg.evaluate("window.scrollBy(0,-60)")
        await pg.screenshot(path=str(out/f"{tag}-phone-mid.png"))
        await pg.evaluate("document.getElementById('list').scrollIntoView({behavior:'instant'})"); await pg.wait_for_timeout(600)
        await pg.screenshot(path=str(out/f"{tag}-phone-form.png"))
        await pg.evaluate("document.getElementById('sample-slot').scrollIntoView({behavior:'instant'})"); await pg.evaluate("window.scrollBy(0,-80)")
        await pg.screenshot(path=str(out/f"{tag}-phone-featured.png"))
        small = await pg.evaluate("""[...document.querySelectorAll('a,button,input,select,textarea,summary')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&(r.height<44||r.width<44)&&!e.closest('.hp')&&!e.closest('[hidden]')&&e.name!='_honey'}).map(e=>e.tagName+':'+(e.textContent||e.name).trim().slice(0,30)+' '+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height))""")
        print("small targets:", small)
        await b.close()
asyncio.run(main())
