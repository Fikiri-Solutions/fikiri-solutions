import React, { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { RadiantLayout, Gradient, Container, Reveal, Button, Heading, Subheading } from '../components/radiant';
import { MarketingChatWidget } from '../components/MarketingChatWidget';
import { TableScroll } from '../components/TableScroll';
import { useAuth } from '../contexts/AuthContext';
import { apiClient } from '../services/apiClient';
import { useToast } from '../components/Toast';
import { 
    Check, 
  Star,
  Loader2,
  CreditCard
} from 'lucide-react';
import { PageMeta } from '../components/PageMeta';
import {
  BUSINESS_PROBLEMS,
  ENGAGEMENT_STEPS,
  FLAGSHIP_OFFERS,
} from '../lib/consultingCatalog';

interface PricingTier {
  name: string;
  price: number;
  period: string;
  description: string;
  features: string[];
  highlighted?: boolean;
  cta: string;
  responses_limit: number | string;
  buttonStyle: string;
  popular?: boolean;
}

const PricingPage: React.FC = () => {
  const navigate = useNavigate();
  const { isAuthenticated } = useAuth();
  const [searchParams] = useSearchParams();
  const { addToast } = useToast();
  const [billingPeriod, setBillingPeriod] = useState<'monthly' | 'yearly'>('monthly');
  const [purchaseType, setPurchaseType] = useState<'trial' | 'immediate'>('trial');
  const [loadingTier, setLoadingTier] = useState<string | null>(null);
  const [hasAutoCheckedOut, setHasAutoCheckedOut] = useState(false);
  
  // Extract checkout logic to reusable function
  const handleCheckout = React.useCallback(async (tierName: string, showToast: boolean = true) => {
    if (loadingTier) return;
    
    try {
      setLoadingTier(tierName);
      const billingPeriodParam = billingPeriod === 'monthly' ? 'monthly' : 'annual';
      const useTrial = purchaseType === 'trial';
      
      if (showToast) {
        addToast({
          type: 'info',
          title: useTrial ? 'Starting Free Trial' : 'Starting Subscription',
          message: useTrial 
            ? 'Card required for verification. You won\'t be charged during your 7-day trial.'
            : 'You\'ll be charged immediately and can start using all features right away.'
        });
      }

      const { checkout_url } = await apiClient.createCheckoutSession(tierName, billingPeriodParam, useTrial);
      window.location.href = checkout_url;
    } catch (error: any) {
      const errorMessage = error?.response?.data?.error || error?.message || 'Failed to start checkout. Please try again.';
      addToast({
        type: 'error',
        title: 'Checkout Failed',
        message: errorMessage
      });
      setLoadingTier(null);
    }
  }, [loadingTier, billingPeriod, purchaseType, addToast]);
  
  // Check for canceled parameter and pre-selected plan
  React.useEffect(() => {
    if (searchParams.get('canceled') === 'true') {
      addToast({
        type: 'info',
        title: 'Checkout Canceled',
        message: 'You can return anytime to select a plan.'
      });
      navigate('/pricing', { replace: true });
      return;
    }
    
    // Check if plan is pre-selected from signup
    const planParam = searchParams.get('plan');
    const billingParam = searchParams.get('billing');
    const autoCheckout = searchParams.get('autoCheckout') === 'true';
    
    if (planParam && isAuthenticated && !hasAutoCheckedOut && autoCheckout) {
      // Set billing period if provided
      if (billingParam === 'annual' || billingParam === 'yearly') {
        setBillingPeriod('yearly');
      }
      
      // Auto-trigger checkout
      setHasAutoCheckedOut(true);
      addToast({
        type: 'success',
        title: 'Account Created!',
        message: 'Starting checkout process...'
      });
      
      // Skip Enterprise tier, trigger checkout for others
      const tierName = planParam.toLowerCase();
      if (tierName !== 'enterprise') {
        handleCheckout(tierName, false);
      }
    } else if (planParam && isAuthenticated && !hasAutoCheckedOut) {
      // Plan selected but no auto-checkout - just show message
      if (billingParam === 'annual' || billingParam === 'yearly') {
        setBillingPeriod('yearly');
      }
      addToast({
        type: 'success',
        title: 'Account Created!',
        message: 'Click "Start Free Trial" to begin your subscription.'
      });
    }
  }, [searchParams, addToast, navigate, isAuthenticated, hasAutoCheckedOut, handleCheckout]);
  
  const pricingTiers: PricingTier[] = [
    {
      name: 'Starter',
      price: billingPeriod === 'monthly' ? 49 : (49 * 12) - Math.round(49 * 12 * 0.10), // Exactly 10% discount
      period: billingPeriod === 'monthly' ? '/month' : '/year',
      description: 'For small businesses getting started with verified core automation',
      responses_limit: 200,
      features: [
        '200 AI responses per month',
        'Core email automation (verified actions)',
        'Simple CRM integration',
        '500 emails/month',
        'Community support',
        'Basic analytics'
      ],
      cta: 'Start Free Trial',
      buttonStyle: 'bg-brand-primary hover:bg-fikiri-400 text-white'
    },
    {
      name: 'Growth',
      price: billingPeriod === 'monthly' ? 99 : (99 * 12) - Math.round(99 * 12 * 0.10), // Exactly 10% discount
      period: billingPeriod === 'monthly' ? '/month' : '/year',
      description: 'For growing businesses that need higher limits and broader automation',
      responses_limit: 800,
      features: [
        '800 AI responses per month',
        'Advanced AI responses',
        'Advanced CRM features',
        '2,000 emails/month',
        'Priority email support',
        'Advanced analytics',
        'Basic integrations',
        'Workflow automation (includes partial actions)'
      ],
      highlighted: true,
      popular: true,
      cta: 'Start Free Trial',
      buttonStyle: 'bg-brand-primary hover:bg-fikiri-400 text-white'
    },
    {
      name: 'Business',
      price: billingPeriod === 'monthly' ? 199 : 1990, // Live yearly amount: two months free
      period: billingPeriod === 'monthly' ? '/month' : '/year',
      description: 'For established businesses that need higher software limits',
      responses_limit: 4000,
      features: [
        '4,000 AI responses per month',
        '10,000 emails/month',
        'Advanced CRM features',
        'Priority email support',
        'Usage analytics',
        'API access',
        'Workflow automation (includes partial actions)',
        'Optional integrations'
      ],
      cta: 'Start Free Trial',
      buttonStyle: 'bg-brand-primary hover:bg-fikiri-400 text-white'
    },
    {
      name: 'Enterprise',
      price: billingPeriod === 'monthly' ? 499 : (499 * 12) - Math.round(499 * 12 * 0.10), // Exactly 10% discount
      period: billingPeriod === 'monthly' ? '/month' : '/year',
      description: 'For large organizations with custom requirements and governance',
      responses_limit: 20000,
      features: [
        '20,000 AI responses per month',
        '50,000 emails/month',
        'Higher limits only by written agreement',
        'Advanced CRM features',
        'Usage analytics',
        'API access',
        'Contact Sales for the written scope'
      ],
      cta: 'Contact Sales',
      buttonStyle: 'bg-brand-primary hover:bg-fikiri-400 text-white'
    }
  ];

  const comparisonFeatures = [
    {
      category: 'Core Features',
      features: [
        { name: 'AI Responses per month', starter: '200', growth: '800', business: '4,000', enterprise: '20,000' },
        { name: 'Core email automation', starter: true, growth: true, business: true, enterprise: true },
        { name: 'Email limit per month', starter: '500', growth: '2,000', business: '10,000', enterprise: '50,000' },
        { name: 'CRM integration', starter: 'Basic', growth: 'Advanced', business: 'Advanced', enterprise: 'Advanced' },
        { name: 'Analytics', starter: 'Basic', growth: 'Advanced', business: 'Advanced', enterprise: 'Advanced' },
        { name: 'Integrations', starter: 'Optional add-ons', growth: 'Optional add-ons', business: 'Optional add-ons', enterprise: 'Optional add-ons' }
      ]
    },
    {
      category: 'Support & Training',
      features: [
        { name: 'Support', starter: 'Community', growth: 'Priority Email', business: 'Priority Email', enterprise: 'Contact Sales' },
        { name: 'Onboarding', starter: 'Self-service', growth: 'Self-service', business: 'Self-service', enterprise: 'Written scope' },
        { name: 'Training', starter: false, growth: false, business: false, enterprise: false },
        { name: 'Documented support targets', starter: false, growth: false, business: false, enterprise: false },
        { name: 'User seats', starter: '1', growth: '3', business: '3', enterprise: '3' },
        { name: 'API access', starter: false, growth: false, business: true, enterprise: true }
      ]
    }
  ];

  return (
    <RadiantLayout>
      <PageMeta route="/pricing" />
      <div className="relative min-h-dvh overflow-x-clip pb-[max(7rem,calc(env(safe-area-inset-bottom)+5.5rem))] sm:pb-[env(safe-area-inset-bottom)]">
        <div className="relative z-10">
      <section className="relative z-10 pb-8 pt-10 sm:pb-10 sm:pt-14" aria-labelledby="pricing-heading">
        <Container>
          <Reveal direction="up" className="max-w-3xl">
            <Subheading dark>Pricing</Subheading>
            <Heading as="h1" id="pricing-heading" dark className="mt-2">
              Know what you are paying for before the work starts.
            </Heading>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-white/85 sm:text-lg">
              Most projects start with a stalled inquiry, a repeated handoff, or a website that never
              reaches the next step. Custom work is scoped in a statement of work. Platform plans stay
              published if you want the Fikiri workspace.
            </p>
            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              <Button to="/intake">Discuss your project</Button>
              <a
                href="#platform-plans"
                className="inline-flex min-h-[44px] items-center justify-center rounded-full bg-white/10 px-4 py-2 text-center font-serif font-medium text-white ring-1 ring-white/20 hover:bg-white/15"
              >
                See platform plans
              </a>
            </div>
          </Reveal>
        </Container>
      </section>

      <div
        data-surface="light"
        className="relative z-10 bg-[#f3ebe3] py-14 text-stone-900 sm:py-16 lg:py-20"
      >
        <Container>
          <Reveal direction="up">
            <Subheading>Where work gets stuck</Subheading>
            <Heading as="h2" className="mt-2 max-w-3xl">
              The price follows the problem, not a software category.
            </Heading>
          </Reveal>
          <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2">
            {BUSINESS_PROBLEMS.map((problem) => (
              <article key={problem.title} className="rounded-2xl border border-stone-200 bg-white px-5 py-5">
                <h3 className="font-serif text-lg font-medium text-stone-900">{problem.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-700">{problem.body}</p>
              </article>
            ))}
          </div>

          <Reveal direction="up" className="mt-14">
            <Subheading>What we do</Subheading>
            <Heading as="h2" className="mt-2 max-w-3xl">
              Three outcomes, then the smallest useful fix.
            </Heading>
          </Reveal>
          <div className="mt-8 grid grid-cols-1 gap-4 lg:grid-cols-3">
            {FLAGSHIP_OFFERS.map((offer) => (
              <article key={offer.id} className="flex h-full flex-col rounded-2xl border border-stone-200 bg-white px-5 py-6">
                <h3 className="font-serif text-xl font-medium text-stone-900">{offer.name}</h3>
                <p className="mt-3 text-sm font-medium leading-relaxed text-orange-800">{offer.pain}</p>
                <p className="mt-2 text-sm leading-relaxed text-stone-700">{offer.outcome}</p>
                <Link
                  to={offer.intakeHref}
                  className="mt-5 inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
                >
                  {offer.cta}
                </Link>
              </article>
            ))}
          </div>

          <Reveal direction="up" className="mt-14">
            <Subheading>How we work</Subheading>
            <Heading as="h2" className="mt-2 max-w-3xl">
              Consult, scope, build, then hand off.
            </Heading>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-stone-700">
              A project does not start until the scope is agreed. We do not promise revenue, rankings,
              lead volume, or a result we have not measured.
            </p>
          </Reveal>
          <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {ENGAGEMENT_STEPS.map((step) => (
              <article key={step.title} className="rounded-2xl border border-stone-200 bg-white px-5 py-5">
                <h3 className="font-serif text-lg font-medium text-stone-900">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-700">{step.body}</p>
              </article>
            ))}
          </div>

          <Reveal direction="up" className="mt-14">
            <Subheading>How pricing works</Subheading>
            <Heading as="h2" className="mt-2 max-w-3xl">
              Three paths. Only one of them is a subscription.
            </Heading>
          </Reveal>
          <div className="mt-8 grid grid-cols-1 gap-4 lg:grid-cols-3">
            <article className="rounded-2xl border border-stone-200 bg-white px-5 py-6">
              <h3 className="font-serif text-xl font-medium text-stone-900">Consulting and implementation</h3>
              <p className="mt-3 text-sm leading-relaxed text-stone-700">
                Websites, custom systems, automation, and AI work are scoped after we see the workflow.
                The proposal names the work, the limits, and the fee. No project begins without agreement.
              </p>
              <Button to="/intake" className="mt-5">
                Discuss your project
              </Button>
            </article>
            <article className="rounded-2xl border border-stone-200 bg-white px-5 py-6">
              <h3 className="font-serif text-xl font-medium text-stone-900">Fikiri platform access</h3>
              <p className="mt-3 text-sm leading-relaxed text-stone-700">
                Published monthly and yearly plans cover email, CRM, and automation in the Fikiri
                application. Trials and checkout stay on this page.
              </p>
              <a
                href="#platform-plans"
                className="mt-5 inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
              >
                See platform plans
              </a>
            </article>
            <article className="rounded-2xl border border-stone-200 bg-white px-5 py-6">
              <h3 className="font-serif text-xl font-medium text-stone-900">Ongoing care</h3>
              <p className="mt-3 text-sm leading-relaxed text-stone-700">
                Optional monthly care covers systems we built or agreed to maintain. List rates are
                $125, $250, or $500 per month. Extra approved time is $125 per hour. Third-party
                software stays the client’s cost. Larger changes need a separate statement of work.
              </p>
              <Link
                to="/intake?services=ongoing_care"
                className="mt-5 inline-flex min-h-[44px] items-center text-sm font-medium text-orange-800 underline-offset-2 hover:underline"
              >
                Discuss ongoing support
              </Link>
            </article>
          </div>
        </Container>
      </div>

      <section id="platform-plans" className="relative py-14 sm:py-20 z-10 overflow-x-hidden">
        <Gradient className="absolute inset-x-2 top-24 bottom-0 rounded-3xl ring-1 ring-black/5 ring-inset opacity-30" />
        <Container className="relative">
          <Reveal direction="up" className="mx-auto mb-10 max-w-3xl text-center">
            <h2 className="text-3xl font-bold text-white sm:text-4xl">Platform plans</h2>
            <p className="mt-3 text-sm leading-relaxed text-white/80 sm:text-base">
              These prices are for Fikiri application access. They are separate from consulting,
              implementation, and monthly care. Phone support, training, custom integrations, and
              dedicated support are scoped in a statement of work or care plan.
            </p>
            <p className="mt-3 text-sm leading-relaxed text-white/75">
              Verified now: core CRM, lead capture, and core automation actions. Optional integrations:
              Gmail, Outlook, Twilio, Slack, Stripe. Some advanced automation actions are marked partial
              or coming soon.
            </p>
            <p className="mt-4 text-sm text-white/75">
              {purchaseType === 'trial' ? (
                <span className="inline-flex max-w-full flex-wrap items-center justify-center gap-2 text-center">
                  <CreditCard className="h-4 w-4 shrink-0" aria-hidden />
                  <span>Card required for free trial verification. No charge during your 7-day trial.</span>
                </span>
              ) : (
                <span className="inline-flex max-w-full flex-wrap items-center justify-center gap-2 text-center">
                  <CreditCard className="h-4 w-4 shrink-0" aria-hidden />
                  <span>Start using all features immediately. Charged today.</span>
                </span>
              )}
            </p>
          </Reveal>

          <Reveal direction="up" delay={0.12} className="mb-10 flex flex-col items-center justify-center gap-4">
            <div className="bg-white/90 backdrop-blur-sm rounded-lg p-1 border border-white/20 shadow-sm flex flex-col sm:flex-row w-full sm:w-auto">
              <button
                onClick={() => setBillingPeriod('monthly')}
                className={`min-h-[44px] px-4 sm:px-6 py-2.5 rounded-md font-medium touch-manipulation transition-all duration-300 ${
                  billingPeriod === 'monthly'
                    ? 'bg-brand-primary text-white'
                    : 'text-stone-800 hover:bg-stone-100'
                }`}
              >
                Monthly
              </button>
              <button
                onClick={() => setBillingPeriod('yearly')}
                className={`min-h-[44px] px-4 sm:px-6 py-2.5 rounded-md font-medium touch-manipulation transition-all duration-300 ${
                  billingPeriod === 'yearly'
                    ? 'bg-brand-primary text-white'
                    : 'text-stone-800 hover:bg-stone-100'
                }`}
              >
                <span>Yearly</span>
                <span className="ml-2 text-xs bg-green-600 text-white px-2 py-1 rounded-full">Annual rate</span>
              </button>
            </div>

            <div className="bg-white/90 backdrop-blur-sm rounded-lg p-1 border border-white/20 shadow-sm flex flex-col sm:flex-row w-full sm:w-auto">
              <button
                onClick={() => setPurchaseType('trial')}
                className={`min-h-[44px] px-4 sm:px-6 py-2.5 rounded-md font-medium touch-manipulation transition-all duration-300 ${
                  purchaseType === 'trial'
                    ? 'bg-brand-primary text-white'
                    : 'text-stone-800 hover:bg-stone-100'
                }`}
              >
                <span>Free Trial</span>
                <span className="ml-2 text-xs bg-brand-primary/90 text-white px-2 py-1 rounded-full">7 days</span>
              </button>
              <button
                onClick={() => setPurchaseType('immediate')}
                className={`min-h-[44px] px-4 sm:px-6 py-2.5 rounded-md font-medium touch-manipulation transition-all duration-300 ${
                  purchaseType === 'immediate'
                    ? 'bg-brand-primary text-white'
                    : 'text-stone-800 hover:bg-stone-100'
                }`}
              >
                Start Now
              </button>
            </div>
          </Reveal>

          <div className="grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-4 md:gap-8">
            {pricingTiers.map((tier, index) => (
              <Reveal
                key={tier.name}
                direction="up"
                delay={index * 0.1}
                className={`relative min-w-0 bg-white/[0.95] backdrop-blur-sm rounded-2xl p-6 sm:p-8 border border-white/30 shadow-lg shadow-orange-950/25 ring-1 ring-white/15 transition-all duration-300 hover:shadow-xl ${
                  tier.highlighted
                    ? 'ring-2 ring-brand-primary/50'
                    : 'hover:border-brand-primary/40'
                }`}
              >
                {tier.popular && (
                  <div className="absolute -top-4 left-1/2 transform -translate-x-1/2">
                    <div className="bg-brand-primary text-white px-4 py-2 rounded-full text-sm font-semibold flex items-center gap-2 shadow-md">
                      <Star className="w-4 h-4" />
                      Most Popular
                    </div>
                  </div>
                )}

                <div className="text-center mb-8">
                  <h3 className="text-2xl font-bold text-stone-900 mb-2">{tier.name}</h3>
                  <div className="flex items-center justify-center mb-4">
                    <span className="text-4xl font-bold text-stone-900">${tier.price}</span>
                    <span className="text-stone-600 ml-2 font-medium">{tier.period}</span>
                  </div>
                  <p className="text-stone-700 text-sm leading-relaxed">{tier.description}</p>
                </div>

                <ul className="space-y-3 mb-8 min-w-0">
                  {tier.features.map((feature, featureIndex) => (
                    <li key={featureIndex} className="flex items-center text-stone-800 min-w-0">
                      <Check className="w-5 h-5 text-green-700 mr-3 flex-shrink-0" aria-hidden />
                      <span className="text-sm text-stone-800 break-words">{feature}</span>
                    </li>
                  ))}
                </ul>

                <button
                  onClick={async () => {
                    if (tier.name === 'Enterprise') {
                      // Navigate to contact or demo page
                      navigate('/signup');
                      return;
                    }

                    if (!isAuthenticated) {
                      // User not logged in - save plan selection and go to signup
                      localStorage.setItem('fikiri-selected-plan', JSON.stringify({
                        tier: tier.name.toLowerCase(),
                        billingPeriod: billingPeriod === 'monthly' ? 'monthly' : 'annual',
                        price: tier.price,
                        period: tier.period
                      }));
                      addToast({
                        type: 'info',
                        title: 'Sign up to continue',
                        message: `We'll set up your ${tier.name} plan after you create your account.`
                      });
                      navigate('/signup?plan=' + tier.name.toLowerCase());
                      return;
                    }

                    // User is authenticated - proceed to checkout
                    await handleCheckout(tier.name.toLowerCase());
                  }}
                  disabled={loadingTier === tier.name}
                  className={`w-full min-h-[44px] touch-manipulation py-3 px-6 rounded-lg font-semibold transition-all duration-300 sm:transform sm:hover:scale-105 disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 ${tier.buttonStyle}`}
                >
                  {loadingTier === tier.name ? (
                    <>
                      <Loader2 className="w-4 h-4 animate-spin" />
                      <span>Processing...</span>
                    </>
                  ) : (
                    <>
                      <CreditCard className="w-4 h-4" />
                      <span>{tier.cta}</span>
                    </>
                  )}
                </button>
              </Reveal>
            ))}
          </div>
        </Container>
      </section>

      {/* Feature Comparison */}
      <section className="relative py-14 sm:py-20 z-10">
        <Container>
          <Reveal direction="up" className="text-center mb-8 sm:mb-16">
            <h2 className="text-3xl sm:text-4xl font-bold mb-4 text-white">
              Compare Plans
            </h2>
            <p className="text-sm text-white/75 sm:hidden">
              Swipe horizontally to compare all plans
            </p>
          </Reveal>

          <Reveal direction="up" delay={0.1} className="bg-white/[0.95] backdrop-blur-sm rounded-2xl border border-white/30 shadow-sm shadow-orange-950/15 overflow-hidden">
            <TableScroll size="wide" label="Compare plans table">
              <table className="w-full table-fixed sm:table-auto">
                <thead>
                  <tr className="border-b border-stone-200">
                    <th className="text-left p-4 sm:p-6 text-stone-900 font-semibold whitespace-nowrap w-[38%] sm:w-auto">Features</th>
                    <th className="text-center p-4 sm:p-6 text-stone-900 font-semibold whitespace-nowrap">Starter</th>
                    <th className="text-center p-4 sm:p-6 text-stone-900 font-semibold whitespace-nowrap">Growth</th>
                    <th className="text-center p-4 sm:p-6 text-stone-900 font-semibold whitespace-nowrap">Business</th>
                    <th className="text-center p-4 sm:p-6 text-stone-900 font-semibold whitespace-nowrap">Enterprise</th>
                  </tr>
                </thead>
                <tbody>
                  {comparisonFeatures.map((category) => (
                    <React.Fragment key={category.category}>
                      <tr className="border-b border-stone-200">
                        <td colSpan={5} className="p-4 text-orange-800 font-semibold text-sm uppercase tracking-wider">
                          {category.category}
                        </td>
                      </tr>
                      {category.features.map((feature, featureIndex) => (
                        <tr key={featureIndex} className="border-b border-stone-100">
                          <td className="table-scroll-cell-wrap p-4 text-stone-800 min-w-[8rem]">{feature.name}</td>
                          <td className="p-4 text-center text-stone-700">
                            {typeof feature.starter === 'boolean' 
                              ? (feature.starter ? <Check className="w-5 h-5 text-green-700 mx-auto" aria-label="Included" /> : <span className="text-stone-400" aria-label="Not included">—</span>)
                              : feature.starter
                            }
                          </td>
                          <td className="p-4 text-center text-stone-700">
                            {typeof feature.growth === 'boolean' 
                              ? (feature.growth ? <Check className="w-5 h-5 text-green-700 mx-auto" aria-label="Included" /> : <span className="text-stone-400" aria-label="Not included">—</span>)
                              : feature.growth
                            }
                          </td>
                          <td className="p-4 text-center text-stone-700">
                            {typeof feature.business === 'boolean' 
                              ? (feature.business ? <Check className="w-5 h-5 text-green-700 mx-auto" aria-label="Included" /> : <span className="text-stone-400" aria-label="Not included">—</span>)
                              : feature.business
                            }
                          </td>
                          <td className="p-4 text-center text-stone-700">
                            {typeof feature.enterprise === 'boolean' 
                              ? (feature.enterprise ? <Check className="w-5 h-5 text-green-700 mx-auto" aria-label="Included" /> : <span className="text-stone-400" aria-label="Not included">—</span>)
                              : feature.enterprise
                            }
                          </td>
                        </tr>
                      ))}
                    </React.Fragment>
                  ))}
                </tbody>
              </table>
            </TableScroll>
          </Reveal>
        </Container>
      </section>

      <section className="relative py-10 z-10 border-t border-white/10">
        <Container>
          <Reveal direction="up">
          <p className="text-center text-white/80 text-sm sm:text-base">
            Questions about consulting, plans, or trials?{' '}
            <Link to="/faq" className="font-medium text-orange-300 hover:text-orange-200 underline-offset-4 hover:underline">
              Read the FAQ
            </Link>
            .
          </p>
          </Reveal>
        </Container>
      </section>
        </div>
      </div>
      <MarketingChatWidget />
    </RadiantLayout>
  );
};

export default PricingPage;
