import {
  Button,
  Container,
  Heading,
  RadiantLayout,
  Reveal,
  Subheading,
} from '@/components/radiant'
import { MarketingChatWidget } from '../components/MarketingChatWidget'
import { PageMeta } from '../components/PageMeta'
import { publicMedia } from '@/lib/publicMedia'
import { INDUSTRY_USE_CASES } from '../lib/consultingCatalog'

export default function IndustriesPage() {
  return (
    <RadiantLayout>
      <PageMeta route="/industries" />
      <div className="relative min-h-dvh overflow-x-hidden pb-[max(7rem,calc(env(safe-area-inset-bottom)+5.5rem))] sm:pb-[env(safe-area-inset-bottom)]">
        <section className="relative z-10 pb-8 pt-10 sm:pb-10 sm:pt-14" aria-labelledby="industries-heading">
          <Container>
            <Reveal direction="up">
              <Subheading dark>Industries</Subheading>
              <Heading as="h1" id="industries-heading" dark className="mt-2 max-w-3xl">
                The same kinds of problems show up in different businesses.
              </Heading>
            </Reveal>
          </Container>
        </section>
        <div
          data-surface="light"
          className="relative z-10 bg-[#f3ebe3] py-14 text-stone-900 sm:py-16 lg:py-20"
        >
          <Container>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {INDUSTRY_USE_CASES.map((industry, index) => {
                const isScreen = industry.id === 'enterprise'
                return (
                  <Reveal key={industry.id} direction="up" delay={0.04 + index * 0.03}>
                    <article className="overflow-hidden rounded-2xl border border-stone-200 bg-white">
                      <div className={`relative aspect-[4/3] w-full${isScreen ? ' bg-[#f6f1e7]' : ''}`}>
                        <img
                          src={publicMedia.landing.industries[industry.id as keyof typeof publicMedia.landing.industries]}
                          alt={isScreen ? `${industry.name} screen` : `${industry.name} photo`}
                          className={`absolute inset-0 h-full w-full object-center ${isScreen ? 'object-contain' : 'object-cover'}`}
                          loading="lazy"
                          decoding="async"
                        />
                      </div>
                      <div className="px-5 py-5">
                        <h2 className="font-serif text-lg font-medium text-stone-900">{industry.name}</h2>
                        <p className="mt-2 text-sm font-medium leading-relaxed text-orange-800">{industry.hook}</p>
                        {industry.note ? (
                          <p className="mt-2 text-xs leading-relaxed text-stone-600">{industry.note}</p>
                        ) : null}
                        {industry.relatedHref && industry.relatedLabel ? (
                          <a
                            href={industry.relatedHref}
                            className="mt-3 inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
                          >
                            {industry.relatedLabel}
                          </a>
                        ) : null}
                      </div>
                    </article>
                  </Reveal>
                )
              })}
            </div>
            <div className="mt-10">
              <Button to="/intake">Discuss your project</Button>
            </div>
          </Container>
        </div>
      </div>
      <MarketingChatWidget />
    </RadiantLayout>
  )
}
