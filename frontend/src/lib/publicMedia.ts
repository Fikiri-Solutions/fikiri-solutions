import { publicAsset } from './publicAsset'

const inImages = (file: string) => publicAsset(`images/${file}`)

/**
 * Single source of truth for public-folder marketing and UI preview images.
 * Keep About vs landing artwork on different paths so pages stay visually distinct.
 */
export const publicMedia = {
  about: {
    services: {
      websites: inImages('about-service-email.png'),
      'custom-software': inImages('about-service-custom-software-board.jpg'),
      automation: inImages('about-service-automation-flow.jpg'),
      ai: inImages('about-service-ai.png'),
      growth: inImages('about-service-growth-path.jpg'),
      cloud: inImages('about-service-cloud.jpg'),
      care: inImages('about-service-care.jpg'),
    },
  },
  landing: {
    /** Approved production hero plates — compositing only; do not recreate. */
    hero: {
      desktop: publicAsset('brand/hero/fikiri-hero-desktop.png'),
      mobile: publicAsset('brand/hero/fikiri-hero-mobile.png'),
      /** Compressed mobile plate for LCP; pair with `mobile` as fallback. */
      mobileWebp: publicAsset('brand/hero/fikiri-hero-mobile.webp'),
      /**
       * One-shot seed→canopy entrance (desktop / wide viewports only).
       * Narrow phones use the static mobile plate instead to keep LCP under control.
       */
      growth: publicAsset('media/baobab-growth-hero.mp4'),
      /**
       * Baked black RGB plate (no alpha). Do not overlay until a transparent export exists.
       * Path kept for when asset cleanup lands.
       */
      tripleF: publicAsset('brand/hero/fikiri-triple-f.png'),
    },
    bento: {
      email: inImages('email.png'),
      /** Person + tablet (lifestyle) — not the in-app UI snapshot; that’s `tab.crm` below Features. */
      crm: inImages('landing-bento-crm.png'),
      automation: inImages('automation.png'),
    },
    services: {
      websites: inImages('landing-service-websites-storefront.jpg'),
      'custom-software': inImages('landing-service-custom-software-board.jpg'),
      automation: inImages('landing-service-automation-loop.jpg'),
      ai: inImages('landing-service-ai-review.jpg'),
      growth: inImages('landing-service-growth-seo-report.jpg'),
      cloud: inImages('landing-service-cloud-racks.jpg'),
      care: inImages('landing-service-care-checklist.jpg'),
    },
    industries: {
      automotive: inImages('landing-industry-automotive.jpg'),
      'home-services': inImages('landing-industry-home-services.jpg'),
      healthcare: inImages('landing-industry-healthcare.jpg'),
      education: inImages('landing-industry-education.jpg'),
      retail: inImages('landing-industry-retail.jpg'),
      hospitality: inImages('landing-industry-hospitality.jpg'),
      professional: inImages('landing-industry-professional.jpg'),
      nonprofits: inImages('landing-industry-nonprofits.jpg'),
      enterprise: inImages('landing-industry-enterprise-systems.jpg'),
      events: inImages('landing-industry-events.jpg'),
    },
    tab: {
      /** Retina product previews (2× Lanczos export) — workspace strip below Features. */
      dashboard: {
        webp: inImages('preview-tabs/dashboard@2x.webp'),
        jpg: inImages('preview-tabs/dashboard@2x.jpg'),
      },
      inbox: {
        webp: inImages('preview-tabs/inbox@2x.webp'),
        jpg: inImages('preview-tabs/inbox@2x.jpg'),
      },
      crm: {
        webp: inImages('preview-tabs/crm@2x.webp'),
        jpg: inImages('preview-tabs/crm@2x.jpg'),
      },
      automations: {
        webp: inImages('preview-tabs/automations@2x.webp'),
        jpg: inImages('preview-tabs/automations@2x.jpg'),
      },
    },
  },
} as const
