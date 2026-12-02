import { build } from "../../studio/node_modules/esbuild/lib/main.js";
import { fileURLToPath } from "node:url";
import { resolve } from "node:path";

const owner = fileURLToPath(new URL(".", import.meta.url));
const studio = resolve(owner, "../../studio/packages/runtime/src/engine");
// Use the pinned Studio renderer, solver and physics. Bind its factory to
// Ribbon's authored face weights without changing the submodule or other pets.
await build({
  stdin: {
    contents:
      'export { createMeshAvatarImpl as createRibbonAvatar } from "./createMeshAvatar.js";',
    resolveDir: studio,
  },
  outfile: resolve(owner, "index.mjs"),
  bundle: true,
  format: "esm",
  plugins: [
    {
      name: "ribbon-rig",
      setup(build) {
        build.onResolve({ filter: /^\.\/rig\.js$/ }, (args) =>
          args.importer === resolve(studio, "createMeshAvatar.js")
            ? { path: resolve(owner, "rig.mjs") }
            : undefined
        );
      },
    },
  ],
});
