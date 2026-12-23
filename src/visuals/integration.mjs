// Makes the blocks of render.mjs work in every Markdown page.
import { satteri } from '@astrojs/markdown-satteri';
import { blocks } from './render.mjs';

export default function visuals() {
  return {
    name: 'visuals',
    hooks: {
      'astro:config:setup'({ config, updateConfig, injectScript }) {
        const options = config.markdown?.processor?.options ?? {};
        updateConfig({
          markdown: {
            processor: satteri({
              ...options,
              mdastPlugins: [
                ...(options.mdastPlugins ?? []),
                {
                  name: 'visuals',
                  code(node) {
                    const render = Object.hasOwn(blocks, node.lang ?? '') && blocks[node.lang];
                    if (render) return { type: 'html', value: render(node.value) };
                  },
                },
              ],
            }),
          },
        });
        injectScript('page', `import '/src/visuals/client.js';`);
      },
    },
  };
}
