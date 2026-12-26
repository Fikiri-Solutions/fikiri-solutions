import { useId, useState } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import {
  Container,
  Button,
  Navbar,
  Footer,
  ClientPartnerships,
  Heading,
  Subheading,
  MarketingBackdrop,
  Reveal,
} from '@/components/radiant'
import { FikiriHeroVisual, FikiriHeroBrandBlock, FikiriHeroSectorSettle } from '@/components/radiant/FikiriHeroVisual'
import { MarketingChatWidget } from '../components/MarketingChatWidget'
import { SectorFitSection } from '../components/SectorFitExplorer'
import { publicMedia } from '@/lib/publicMedia'
import { trackSectorExplorerCta } from '../lib/sectorFitAnalytics'
import { PageMeta } from '../components/PageMeta'
import {
  BUSINESS_PROBLEMS,
  CONSULTING_SERVICES,
  ENGAGEMENT_STEPS,
  FLAGSHIP_OFFERS,
} from '../lib/consultingCatalog'

const workLinkClass =
  'inline-flex min-h-[44px] min-w-[44px] items-center justify-center rounded-full border border-transparent bg-white/10 px-4 py-2 text-center font-serif font-medium !text-white ring-1 ring-white/20 touch-manipulation transition-colors duration-200 hover:bg-white/15 sm:w-auto sm:py-2.5'

function Hero() {
  const sectorHeadingId = useId()

  return (
    <FikiriHeroVisual>
      {/*
        Overlay nav floats on the hero field (tree continues behind).
        Content keeps its own top padding so type/CTAs clear the controls.
      */}
      <Navbar tone="onDark" variant="marketing" overlay />

      <Container className="relative pt-[4.75rem] sm:pt-24 md:pt-28">
        {/*
          Reserve vertical space so the absolute tree reads as the hero field,
          then brand + CTAs + Sector Fit continue in the same continuous section.
        */}
        <div className="flex min-h-[min(48vw,260px)] flex-col justify-end pb-1 pt-2 sm:min-h-[min(46vw,380px)] sm:pb-2 sm:pt-4 md:min-h-[min(42vw,440px)] md:pb-4 lg:min-h-[min(40vw,480px)]">
          <FikiriHeroBrandBlock />
        </div>

        {/* CTAs above Sector Fit so phones see a clear next step before the long form. */}
        <div className="mt-5 flex flex-col items-stretch justify-center gap-3 px-2 sm:mt-8 sm:flex-row sm:items-center sm:gap-4 sm:px-0">
          <Button
            to="/intake"
            className="w-full sm:w-auto"
            onClick={() => trackSectorExplorerCta('intake')}
          >
            Discuss your project
          </Button>
          {/* Hard link: /work/ is a static lookbook, not an SPA route */}
          <a href="/work/" className={`${workLinkClass} w-full`}>
            Explore our work
          </a>
        </div>
        <p className="mt-3 px-2 text-center text-sm text-white/75 sm:mt-4">
          Already using Fikiri?{' '}
          <a
            href="/login"
            className="font-medium !text-orange-300 underline-offset-2 hover:!text-orange-200 hover:underline"
          >
            Log in
          </a>
          {' · '}
          <a
            href="/pricing"
            className="font-medium !text-orange-300 underline-offset-2 hover:!text-orange-200 hover:underline"
            onClick={() => trackSectorExplorerCta('pricing')}
          >
            Platform plans
          </a>
        </p>
        <ul className="mt-4 flex list-none flex-wrap items-center justify-center gap-x-3 gap-y-1 px-2 text-center text-xs tracking-wide text-white/65 sm:text-sm">
          <li>Custom software</li>
          <li aria-hidden className="text-white/35">
            •
          </li>
          <li>Practical automation</li>
          <li aria-hidden className="text-white/35">
            •
          </li>
          <li>Websites &amp; ecommerce</li>
          <li aria-hidden className="text-white/35">
            •
          </li>
          <li>AI integration</li>
          <li aria-hidden className="text-white/35">
            •
          </li>
          <li>Ongoing support</li>
        </ul>

        <FikiriHeroSectorSettle className="px-2 pb-12 pt-8 sm:pb-16 sm:pt-10 md:pb-20">
          <SectorFitSection headingId={sectorHeadingId} tone="onDark" />
        </FikiriHeroSectorSettle>
      </Container>
    </FikiriHeroVisual>
  )
}

/**
 * In-app screen snapshots: `public/images/preview-tabs/*@2x.{webp,jpg}` (see `publicMedia.landing.tab`).
 * Renders in the **lower** product-preview block (under the Features bento), not in the bento images.
 */
const previewTabs = [
  { key: 'dashboard', label: 'Dashboard', image: publicMedia.landing.tab.dashboard },
  { key: 'inbox', label: 'Inbox', image: publicMedia.landing.tab.inbox },
  { key: 'crm', label: 'CRM', image: publicMedia.landing.tab.crm },
  { key: 'automations', label: 'Automations', image: publicMedia.landing.tab.automations },
] as const

type PreviewTabImageSrc = { webp: string; jpg: string }

function PreviewTabImage({ src, alt }: { src: PreviewTabImageSrc; alt: string }) {
  const reduceMotion = useReducedMotion()
  return (
    <motion.div
      className="w-full"
      initial={reduceMotion ? false : { opacity: 0.35, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4, ease: 'easeOut' }}
    >
      <picture>
        <source srcSet={src.webp} type="image/webp" />
        <img
          src={src.jpg}
          alt={alt}
          width={2560}
          height={1458}
          sizes="(max-width: 640px) 100vw, 56rem"
          className="h-auto w-full object-contain object-top"
          loading="lazy"
          decoding="async"
        />
      </picture>
    </motion.div>
  )
}

function FeatureSection() {
  const [active, setActive] = useState(0)
  const current = previewTabs[active]

  return (
    <div className="overflow-hidden">
      <Container>
        <Reveal direction="up">
          <Heading as="h2" dark className="max-w-3xl">
            The Fikiri platform remains an optional product path.
          </Heading>
          <p className="mx-auto mt-3 max-w-2xl text-center text-sm leading-relaxed text-white/75 sm:text-base">
            Some teams want a ready workspace for email, CRM, and scheduling. Custom consulting and
            implementation are scoped separately.
          </p>
        </Reveal>

        <Reveal direction="up" delay={0.1}>
          <div className="mt-6 flex max-w-3xl flex-wrap items-center justify-center gap-2 sm:mx-auto sm:mt-8">
            {previewTabs.map((tab, i) => (
              <button
                key={tab.key}
                onClick={() => setActive(i)}
                type="button"
                className={`min-h-[44px] touch-manipulation rounded-full px-4 py-2 text-sm font-medium transition-all duration-200 sm:px-4 ${
                  i === active
                    ? 'scale-[1.02] bg-primary text-primary-foreground shadow-md shadow-brand-primary/25'
                    : 'bg-white/15 text-white/85 ring-1 ring-white/25 hover:bg-white/20 hover:text-white'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </Reveal>

        <Reveal direction="scale" delay={0.16} className="mt-5 sm:mt-6">
          <div className="flex justify-center px-1 sm:px-0">
            {/* Product window chrome — keeps UI crisp without soft overlay wash */}
            <div className="relative w-full max-w-4xl overflow-hidden rounded-2xl bg-[#f7f4f0] shadow-[0_24px_60px_-20px_rgba(20,15,12,0.65)] ring-1 ring-white/25">
              <div
                className="flex items-center gap-2 border-b border-black/5 bg-[#efeae4] px-3 py-2.5 sm:px-4"
                aria-hidden
              >
                <span className="h-2.5 w-2.5 rounded-full bg-[#e0684f]/90" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#e0b24f]/90" />
                <span className="h-2.5 w-2.5 rounded-full bg-[#6fbe73]/90" />
                <span className="ml-2 truncate rounded-md bg-white/70 px-2.5 py-0.5 text-[11px] font-medium tracking-wide text-[#5c534c] ring-1 ring-black/5 sm:text-xs">
                  app.fikirisolutions.com · {current.label}
                </span>
              </div>
              <div className="relative w-full bg-white">
                <PreviewTabImage key={current.key} src={current.image} alt={`${current.label} preview`} />
              </div>
            </div>
          </div>
        </Reveal>
      </Container>
    </div>
  )
}

function ProblemsSection() {
  return (
    <Container>
      <Reveal direction="up">
        <Subheading dark>Where work gets stuck</Subheading>
        <Heading as="h2" dark className="mt-2 max-w-3xl">
          How many times does the same customer information get entered?
        </Heading>
        <p className="mt-4 max-w-2xl text-white/80">
          Most projects start with a daily friction, not a software category. We look at the handoff first,
          then choose the smallest useful fix.
        </p>
      </Reveal>
      <div className="mt-8 grid grid-cols-1 gap-4 sm:mt-10 md:grid-cols-2">
        {BUSINESS_PROBLEMS.map((problem, index) => (
          <Reveal key={problem.title} direction="up" delay={0.06 + index * 0.06}>
            <article className="rounded-2xl border border-white/10 bg-black/25 px-5 py-5 backdrop-blur-sm">
              <h3 className="font-serif text-lg font-medium text-white">{problem.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-white/75">{problem.body}</p>
            </article>
          </Reveal>
        ))}
      </div>
    </Container>
  )
}

function OffersSection() {
  return (
    <Container>
      <div id="offers" className="scroll-mt-24">
        <Reveal direction="up">
          <Subheading dark>Where to start</Subheading>
          <Heading as="h2" dark className="mt-2 max-w-3xl">
            Three outcomes, then the service that fits.
          </Heading>
          <p className="mt-4 max-w-2xl text-white/80">
            You can still ask for one service. These are the outcomes most projects are built around.
          </p>
        </Reveal>
        <div className="mt-8 grid grid-cols-1 gap-4 sm:mt-10 lg:grid-cols-3">
          {FLAGSHIP_OFFERS.map((offer, index) => (
            <Reveal key={offer.id} direction="up" delay={0.04 + index * 0.04}>
              <article className="flex h-full flex-col rounded-2xl border border-white/10 bg-white/[0.95] px-5 py-5 text-left text-stone-900 shadow-md shadow-orange-950/20">
                <h3 className="font-serif text-xl font-medium leading-snug">{offer.name}</h3>
                <p className="mt-3 text-sm leading-relaxed text-stone-700">{offer.pain}</p>
                <p className="mt-2 text-sm font-medium leading-relaxed text-stone-900">{offer.outcome}</p>
                <a
                  href={offer.proofHref}
                  className="mt-3 inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
                >
                  {offer.proofLabel}
                </a>
                <a
                  href={offer.intakeHref}
                  className="mt-auto inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
                >
                  {offer.cta}
                </a>
              </article>
            </Reveal>
          ))}
        </div>
      </div>
    </Container>
  )
}

function ServicesSection() {
  return (
    <Container>
      <div id="services" className="scroll-mt-24">
        <Reveal direction="up">
          <Subheading>Services</Subheading>
          <Heading as="h2" className="mt-2 max-w-3xl">
            Consulting, builds, and support around the business.
          </Heading>
          <p className="mt-4 max-w-2xl text-stone-700">
            Not every business needs an AI agent. Some just need a cleaner handoff, a better website, or a
            system the team can actually use.
          </p>
        </Reveal>
        <div className="mt-8 grid grid-cols-1 gap-4 sm:mt-10 md:grid-cols-2 xl:grid-cols-3">
          {CONSULTING_SERVICES.map((service, index) => {
            const isScreen = service.id === 'custom-software' || service.id === 'automation' || service.id === 'ai' || service.id === 'growth' || service.id === 'care'
            return (
            <Reveal key={service.id} direction="up" delay={0.04 + index * 0.04}>
              <article className="flex h-full flex-col overflow-hidden rounded-2xl border border-stone-200 bg-white text-left text-stone-900 shadow-sm">
                <div className={`relative aspect-[4/3] w-full${isScreen ? ' bg-[#f6f1e7]' : ''}`}>
                  <img
                    src={publicMedia.landing.services[service.id as keyof typeof publicMedia.landing.services]}
                    alt={isScreen ? `${service.name} screen` : `${service.name} photo`}
                    className={`absolute inset-0 h-full w-full object-center ${isScreen ? 'object-contain' : 'object-cover'}`}
                    loading="lazy"
                    decoding="async"
                  />
                </div>
                <div className="flex flex-1 flex-col px-5 py-5">
                  <h3 className="text-[11px] font-semibold uppercase tracking-[0.16em] text-orange-700">
                    {service.name}
                  </h3>
                  <p className="mt-2 font-serif text-lg font-medium leading-snug">{service.headline}</p>
                  <p className="mt-2 text-sm leading-relaxed text-stone-700">{service.description}</p>
                  <a
                    href={service.intakeHref}
                    className="mt-4 inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
                  >
                    {service.cta}
                  </a>
                </div>
              </article>
            </Reveal>
            )
          })}
        </div>
      </div>
    </Container>
  )
}

function ExpectSection() {
  return (
    <Container>
      <Reveal direction="up">
        <Subheading>What to expect</Subheading>
        <Heading as="h2" className="mt-2 max-w-3xl">
          Discover, scope, build, validate, hand off, then care if you want it.
        </Heading>
      </Reveal>
      <div className="mt-8 grid grid-cols-1 gap-4 sm:mt-10 md:grid-cols-2 xl:grid-cols-3">
        {ENGAGEMENT_STEPS.map((step, index) => (
          <Reveal key={step.title} direction="up" delay={0.04 + index * 0.04}>
            <article className="h-full rounded-2xl border border-stone-200 bg-white px-5 py-5">
              <h3 className="font-serif text-lg font-medium text-stone-900">{step.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-stone-700">{step.body}</p>
            </article>
          </Reveal>
        ))}
      </div>
    </Container>
  )
}

function FitSection() {
  return (
    <Container>
      <Reveal direction="up">
        <Subheading>Choose the right fit</Subheading>
        <Heading as="h2" className="mt-2 max-w-3xl">
          A client-owned implementation, or the Fikiri platform.
        </Heading>
      </Reveal>
      <div className="mt-8 grid grid-cols-1 gap-4 sm:mt-10 md:grid-cols-2">
        <article className="rounded-2xl border border-stone-200 bg-white px-5 py-6 text-stone-900 shadow-sm">
          <h3 className="font-serif text-xl font-medium">Custom consulting and implementation</h3>
          <p className="mt-3 text-sm leading-relaxed text-stone-700">
            We scope a private system around your workflow, tools, and ownership needs. Project fees are
            agreed in a statement of work before build starts.
          </p>
          <Button to="/intake" className="mt-5">
            Discuss your project
          </Button>
        </article>
        <article className="rounded-2xl border border-[#2a211c] bg-[#1c1510] px-5 py-6">
          <h3 className="font-serif text-xl font-medium text-white">Fikiri platform access</h3>
          <p className="mt-3 text-sm leading-relaxed text-white/75">
            Existing plans cover the digital product pathway: email, CRM, and automation in the Fikiri
            application. Trials and checkout stay on the pricing page.
          </p>
          <div className="mt-5 flex flex-col gap-3 sm:flex-row">
            <Button to="/pricing">See platform plans</Button>
            <Button
              to="/signup"
              variant="secondary"
              className="border-white/20 bg-white/10 !text-white ring-white/20 hover:bg-white/15"
            >
              Start a platform trial
            </Button>
          </div>
        </article>
      </div>
    </Container>
  )
}

export default function RadiantLandingPage() {
  return (
    <div className="mobile-layout-root relative min-h-dvh overflow-x-hidden pb-[max(7rem,calc(env(safe-area-inset-bottom)+5.5rem))] font-serif text-foreground sm:pb-[env(safe-area-inset-bottom)]">
      <PageMeta route="/" />
      <MarketingBackdrop />
      <div className="relative z-10">
        <Hero />
        <main className="relative pb-[env(safe-area-inset-bottom)]">
          <div className="relative py-14 sm:py-16 lg:py-20">
            <div
              className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-brand-primary/40 to-transparent"
              aria-hidden
            />
            <ProblemsSection />
            <div className="pt-14 sm:pt-16">
              <OffersSection />
            </div>
          </div>
          <div
            data-surface="light"
            className="relative bg-[#f3ebe3] py-14 text-stone-900 sm:py-16 lg:py-20"
          >
            <ServicesSection />
          </div>
        </main>
        <ClientPartnerships />
        <div
          data-surface="light"
          className="relative bg-[#f3ebe3] py-14 text-stone-900 sm:py-16"
        >
          <ExpectSection />
          <div className="pt-14 sm:pt-16">
            <FitSection />
          </div>
        </div>
        <div className="relative py-14 sm:py-16">
          <FeatureSection />
        </div>
        <Footer />
      </div>
      <MarketingChatWidget />
    </div>
  )
}
