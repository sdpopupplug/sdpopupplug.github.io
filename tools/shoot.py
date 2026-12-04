import asyncio, pathlib
from playwright.async_api import async_playwright
root = pathlib.Path(__file__).resolve().parent.parent
out = root / "screenshots-preview"; out.mkdir(exist_ok=True)
async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        # og image
        pg = await b.new_page(viewport={"width":1200,"height":630})
        await pg.goto((root/"tools/og.html").as_uri()); await pg.screenshot(path=str(root/"og-image.png"))
        for name,(w,h,scale) in {"phone-390x844":(390,844,2),"desktop-1280x800":(1280,800,1)}.items():
            ctx = await b.new_context(viewport={"width":w,"height":h}, device_scale_factor=scale, is_mobile=(w<500), has_touch=(w<500))
            pg = await ctx.new_page()
            errs=[]; pg.on("console", lambda m: errs.append(m.text) if m.type=="error" else None); pg.on("pageerror", lambda e: errs.append(str(e)))
            await pg.goto((root/"index.html").as_uri())
            await pg.screenshot(path=str(out/f"{name}-top.png"))
            await pg.screenshot(path=str(out/f"{name}-full.png"), full_page=True)
            sw = await pg.evaluate("document.documentElement.scrollWidth")
            print(name, "scrollWidth", sw, "errors", errs)
            # tap target check
            small = await pg.evaluate("""[...document.querySelectorAll('a,button,input,select,textarea')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&(r.height<44||r.width<44)&&!e.closest('.hp')}).map(e=>e.tagName+':'+(e.textContent||e.name).trim().slice(0,30)+' '+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height))""")
            print(name, "small targets:", small)
            await ctx.close()
        await b.close()
asyncio.run(main())
