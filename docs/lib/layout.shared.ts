import type { BaseLayoutProps } from 'fumadocs-ui/layouts/shared';

export function baseOptions(): BaseLayoutProps {
  return {
    nav: {
      title: 'Preflight',
    },
    githubUrl: 'https://github.com/harisssikram/PreFlight',
    links: [
      {
        text: 'Preflight for Teams',
        url: '/docs/teams',
        active: 'nested-url',
      },
    ],
  };
}
