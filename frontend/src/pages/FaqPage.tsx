import React from 'react'
import { Link } from 'react-router-dom'
import { RadiantLayout, Container } from '../components/radiant'
import { MarketingChatWidget } from '../components/MarketingChatWidget'
import { PageMeta } from '../components/PageMeta'
import { ArrowRight } from 'lucide-react'

/** Pricing & product FAQs (moved from /pricing). */
export const PRICING_FAQ_ITEMS = [
  {
    question: 'Do I need a Fikiri subscription to work with you?',
    answer:
      'No. Fikiri consults, builds custom systems, and supports agreed work. The Fikiri platform is an optional product pathway with its own plans and trial. Custom projects are scoped separately.',
  },
  {
    question: 'What happens after I submit the consultation form?',
    answer:
      'We review what you shared and discuss the right next step, whether that is a focused improvement, a custom build, or an existing solution. A project does not start until scope and agreement are in place.',
  },
  {
    question: 'Do you reward client referrals?',
    answer:
      'Yes. Current clients who introduce a new business can choose an 8% cash reward or 10% savings on upcoming Fikiri maintenance, based on the referred client’s initial project fee. The reward is earned once that project is paid in full. See the Referrals page for details.',
  },
  {
    question: 'Which plan is right for me?',
    answer:
      'Platform plans cover Fikiri application access and monthly usage limits. Starter and Growth are $49 and $99. Business is the higher-limit software plan. Enterprise is Contact Sales, with published default caps and any increase set in writing. Implementation, training, and ongoing care are separate from the subscription.',
  },
  {
    question: 'Can I change plans anytime?',
    answer:
      "Yes! You can upgrade or downgrade your plan at any time. Changes take effect immediately, and we'll prorate any billing differences.",
  },
  {
    question: 'Do you offer a free trial?',
    answer:
      'Yes. All plans include a 7-day free trial. A card is required for verification, and you are not charged during the trial.',
  },
  {
    question: 'What happens if I exceed my response limit?',
    answer:
      "We'll notify you when you're approaching your limit. You can upgrade your plan or purchase additional responses as needed.",
  },
  {
    question: 'Are all automation actions production-complete today?',
    answer:
      'No. Core automation paths are live now. Some advanced actions are marked as partial or coming soon in Automation Studio so teams can plan safely.',
  },
] as const

const FaqPage: React.FC = () => {
  return (
    <RadiantLayout>
      <PageMeta route="/faq" />
      <div className="relative min-h-dvh overflow-x-clip pb-[max(7rem,calc(env(safe-area-inset-bottom)+5.5rem))] sm:pb-[env(safe-area-inset-bottom)]">
        <div className="relative z-10">
          <section className="relative py-16 sm:py-20 z-10">
            <Container>
              <div className="max-w-4xl mx-auto text-center">
                <h1 className="mb-4 font-serif text-4xl font-bold text-white sm:text-5xl">
                  Frequently asked questions
                </h1>
                <p className="mb-8 font-serif text-lg text-white/65">
                  Consulting, platform plans, and how Fikiri fits your team.
                </p>
                <Link
                  to="/pricing"
                  className="inline-flex items-center gap-2 text-sm font-medium text-orange-300 hover:text-orange-200"
                >
                  View pricing &amp; plans
                  <ArrowRight className="w-4 h-4" aria-hidden />
                </Link>
              </div>
            </Container>
          </section>

          <section className="relative pb-20 z-10">
            <Container>
              <div className="max-w-4xl mx-auto">
                <div className="space-y-6">
                  {PRICING_FAQ_ITEMS.map((faq, index) => (
                    <div
                      key={index}
                      className="bg-white/[0.95] backdrop-blur-sm rounded-xl p-6 border border-white/25 shadow-sm shadow-orange-950/15 font-serif"
                    >
                      <h2 className="text-lg font-semibold text-stone-900 mb-3">{faq.question}</h2>
                      <p className="text-stone-600">{faq.answer}</p>
                    </div>
                  ))}
                </div>
              </div>
            </Container>
          </section>
        </div>
      </div>
      <MarketingChatWidget />
    </RadiantLayout>
  )
}

export default FaqPage
