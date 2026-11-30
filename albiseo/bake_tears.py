"""Bake the authored tear animation into a transparent sheet at the rig's rest pose."""
import base64
from pathlib import PurePosixPath
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

RECT = [482, 522, 315, 92]
FRAMES, COLUMNS, FPS = 28, 6, 16


def bake(repo, rig):
    # Supply authored modules directly to a private browser page at build time.
    origin = "http://pack.test"

    def serve(route):
        path = urlsplit(route.request.url).path
        if path == "/":
            return route.fulfill(content_type="text/html", body="<!doctype html><body></body>")
        name = PurePosixPath(path).name
        if path == "/packages/ribbon-tears/tears.mjs":
            source = repo / path.lstrip("/")
        elif path == "/studio/packages/runtime/src/engine/" + name and name.endswith(".js"):
            source = repo / "studio/packages/runtime/src/engine" / name
        else:
            return route.abort()
        route.fulfill(content_type="text/javascript", body=source.read_bytes())

    with sync_playwright() as browser_api:
        browser = browser_api.chromium.launch()
        page = browser.new_page(reduced_motion="no-preference")
        page.route(origin + "/**", serve)
        page.goto(origin)
        png = page.evaluate("""async ({rig, rect:[x,y,w,h], frames, cols, fps}) => {
            const {createTears} = await import('/packages/ribbon-tears/tears.mjs');
            const {PARAMS} = await import('/studio/packages/runtime/src/engine/rig.js');
            const rest = Object.fromEntries(PARAMS.map(p => [p.id,p.def]));
            rig.view = {...rig.view, padTop:0, padSide:0};
            const canvas = document.createElement('canvas');
            canvas.width = rig.image.width; canvas.height = rig.image.height;
            document.body.append(canvas);
            const clip = createTears(canvas, rig), svg = canvas.nextElementSibling;
            const atlas = document.createElement('canvas');
            atlas.width = cols*w; atlas.height = Math.ceil(frames/cols)*h;
            const ctx = atlas.getContext('2d');
            clip.setSad(true);
            for(let i=0;i<frames;i++) {
                clip.draw(1/fps, () => rest);
                svg.setAttribute('width',w); svg.setAttribute('height',h);
                svg.setAttribute('viewBox',[x,y,w,h].join(' '));
                const bytes = new XMLSerializer().serializeToString(svg);
                const url = URL.createObjectURL(new Blob([bytes],{type:'image/svg+xml'}));
                const image = new Image();
                image.src = url; await image.decode();
                ctx.drawImage(image,(i%cols)*w,Math.floor(i/cols)*h);
                URL.revokeObjectURL(url);
            }
            return atlas.toDataURL().split(',')[1];
        }""", dict(rig=rig, rect=RECT, frames=FRAMES, cols=COLUMNS, fps=FPS))
        return base64.b64decode(png)
