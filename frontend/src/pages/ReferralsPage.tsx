import { Check, X } from 'lucide-react'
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

const INTRODUCE_HREF = '/contact?topic=referral'

const REWARDS = [
  {
    rate: '8%',
    name: 'Cash reward',
    detail: 'Paid on the referred client’s initial qualifying project value.',
  },
  {
    rate: '10%',
    name: 'Maintenance reward',
    detail: 'Applied as savings on your upcoming Fikiri monthly maintenance.',
  },
] as const

const EXAMPLES = [1200, 1500, 1700, 2000, 2500, 3000] as const

const QUALIFIES = [
  'The business is new to Fikiri and not already in our pipeline.',
  'They sign a qualifying initial project or statement of work.',
  'The reward is earned once that project is paid in full.',
  'It is calculated on the collected service fee for the initial project only.',
] as const

const EXCLUDED = [
  'Taxes, processing fees, hosting, and domains',
  'Ad spend, software subscriptions, licenses, and hardware',
  'API, AI, SMS, and email usage',
  'Travel, reimbursables, and other pass-through costs',
  'Renewals, maintenance, and later projects unless agreed in writing',
] as const

const usd = (n: number) => `$${Math.round(n).toLocaleString('en-US')}`

export default function ReferralsPage() {
  return (
    <RadiantLayout>
      <PageMeta route="/referrals" />
      <div className="relative min-h-dvh overflow-x-hidden pb-[max(7rem,calc(env(safe-area-inset-bottom)+5.5rem))] sm:pb-[env(safe-area-inset-bottom)]">
        <section className="relative z-10 pb-10 pt-10 sm:pb-12 sm:pt-14" aria-labelledby="referrals-heading">
          <Container>
            <Reveal direction="up">
              <Subheading dark>Client referrals</Subheading>
              <Heading as="h1" id="referrals-heading" dark className="mt-2 max-w-3xl">
                You send good business our way. We reward you when it closes.
              </Heading>
              <p className="mt-5 max-w-2xl font-serif text-lg text-white/70">
                For current Fikiri clients. Introduce a business that needs a website, a system, or automation,
                and choose how you are rewarded once their project is paid.
              </p>
              <p className="mt-3 max-w-2xl font-serif text-sm text-white/55">
                Only share someone’s contact details if they’ve agreed to hear from us.
              </p>
              <div className="mt-7">
                <Button to={INTRODUCE_HREF}>Introduce a business</Button>
              </div>
            </Reveal>
          </Container>
        </section>

        <div data-surface="light" className="relative z-10 bg-[#f3ebe3] py-14 text-stone-900 sm:py-16 lg:py-20">
          <Container>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {REWARDS.map((reward, index) => (
                <Reveal key={reward.name} direction="up" delay={0.04 + index * 0.04}>
                  <article className="h-full rounded-2xl border border-stone-200 bg-white px-6 py-6">
                    <p className="font-serif text-4xl font-semibold text-orange-700">{reward.rate}</p>
                    <h2 className="mt-2 font-serif text-xl font-medium text-stone-900">{reward.name}</h2>
                    <p className="mt-2 text-sm leading-relaxed text-stone-600">{reward.detail}</p>
                  </article>
                </Reveal>
              ))}
            </div>

            <Reveal direction="up" delay={0.08}>
              <div className="mt-10 overflow-x-auto rounded-2xl border border-stone-200 bg-white">
                <table className="w-full min-w-[320px] text-left text-sm">
                  <caption className="px-5 pt-5 text-left font-serif text-lg font-medium text-stone-900">
                    Examples
                  </caption>
                  <thead>
                    <tr className="border-b border-stone-200 text-stone-500">
                      <th scope="col" className="px-5 py-3 font-medium">Initial project</th>
                      <th scope="col" className="px-5 py-3 font-medium">Cash (8%)</th>
                      <th scope="col" className="px-5 py-3 font-medium">Maintenance (10%)</th>
                    </tr>
                  </thead>
                  <tbody>
                    {EXAMPLES.map((amount) => (
                      <tr key={amount} className="border-b border-stone-100 last:border-0">
                        <td className="px-5 py-3 text-stone-900">{usd(amount)}</td>
                        <td className="px-5 py-3 text-stone-700">{usd(amount * 0.08)}</td>
                        <td className="px-5 py-3 text-stone-700">{usd(amount * 0.1)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Reveal>

            <div className="mt-10 grid grid-cols-1 gap-4 md:grid-cols-2">
              <Reveal direction="up" delay={0.04}>
                <section className="h-full rounded-2xl border border-stone-200 bg-white px-6 py-6">
                  <h2 className="font-serif text-xl font-medium text-stone-900">When a referral qualifies</h2>
                  <ul className="mt-4 space-y-3 text-sm leading-relaxed text-stone-700">
                    {QUALIFIES.map((item) => (
                      <li key={item} className="flex gap-3">
                        <Check className="mt-0.5 h-4 w-4 shrink-0 text-orange-700" aria-hidden />
                        {item}
                      </li>
                    ))}
                  </ul>
                </section>
              </Reveal>
              <Reveal direction="up" delay={0.08}>
                <section className="h-full rounded-2xl border border-stone-200 bg-white px-6 py-6">
                  <h2 className="font-serif text-xl font-medium text-stone-900">Not included in the reward</h2>
                  <ul className="mt-4 space-y-3 text-sm leading-relaxed text-stone-700">
                    {EXCLUDED.map((item) => (
                      <li key={item} className="flex gap-3">
                        <X className="mt-0.5 h-4 w-4 shrink-0 text-stone-400" aria-hidden />
                        {item}
                      </li>
                    ))}
                  </ul>
                </section>
              </Reveal>
            </div>

            <Reveal direction="up" delay={0.06}>
              <div className="mt-10 max-w-3xl">
                <p className="text-sm leading-relaxed text-stone-600">
                  Your reward choice is final once it is issued or applied. Maintenance savings have no cash value,
                  cannot be transferred, and carry over to your next care invoice. Please don’t quote prices or
                  promise scope on our behalf; we handle that directly. Full terms are in the referral agreement,
                  and the program may change for future referrals.
                </p>
                <div className="mt-7">
                  <Button to={INTRODUCE_HREF}>Introduce a business</Button>
                </div>
              </div>
            </Reveal>
          </Container>
        </div>
      </div>
      <MarketingChatWidget />
    </RadiantLayout>
  )
}
