// @ts-check
import { defineConfig } from 'astro/config';
import starlight from '@astrojs/starlight';
import mermaid from 'astro-mermaid';

export default defineConfig({
  site: 'https://learn.sushantprasai.com.np',
  integrations: [
    // Must come before Starlight so it sees the mermaid code blocks first.
    mermaid({ autoTheme: true }),
    starlight({
      title: 'Learn',
      description: 'Working notes on infrastructure engineering, from basics to advanced.',
      social: [
        { icon: 'github', label: 'GitHub', href: 'https://github.com/prasaisushant/learn' },
      ],
      // Add one group per module as its first page is published.
      sidebar: [{ label: 'Roadmap', link: '/' }],
    }),
  ],
});
