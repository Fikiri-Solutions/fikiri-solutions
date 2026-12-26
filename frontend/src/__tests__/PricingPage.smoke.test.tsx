import { beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { HelmetProvider } from 'react-helmet-async'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import PricingPage from '../pages/PricingPage'

vi.mock('../components/MarketingChatWidget', () => ({
  MarketingChatWidget: () => null,
}))

vi.mock('../contexts/AuthContext', () => ({
  useAuth: () => ({
    user: null,
    isAuthenticated: false,
    isLoading: false,
  }),
}))

vi.mock('../components/Toast', () => ({
  useToast: () => ({ addToast: vi.fn() }),
}))

vi.mock('../components/radiant/Navbar', () => ({
  Navbar: () => <nav data-testid="navbar">Navbar</nav>,
}))

vi.mock('../components/radiant', async () => {
  const actual = await vi.importActual<typeof import('../components/radiant')>('../components/radiant')
  return {
    ...actual,
    Navbar: () => <nav data-testid="navbar">Navbar</nav>,
    AnimatedBackground: () => null,
    MarketingBackdrop: () => null,
  }
})

function renderPricing() {
  return render(
    <HelmetProvider>
      <MemoryRouter initialEntries={['/pricing']}>
        <Routes>
          <Route path="/pricing" element={<PricingPage />} />
          <Route path="/intake" element={<div>Intake page</div>} />
          <Route path="/signup" element={<div>Signup page</div>} />
          <Route path="/faq" element={<div>FAQ page</div>} />
        </Routes>
      </MemoryRouter>
    </HelmetProvider>
  )
}

describe('Pricing page', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('leads with consulting scope, process, and a project CTA', () => {
    renderPricing()
    expect(
      screen.getByRole('heading', { name: /know what you are paying for before the work starts/i })
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /customer growth system/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /business operations system/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /intelligent business system/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /^consult$/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /^scope$/i })).toBeInTheDocument()
    expect(screen.getAllByRole('link', { name: /discuss your project/i })[0]).toHaveAttribute(
      'href',
      '/intake'
    )
    expect(screen.getByRole('link', { name: /discuss customer growth/i })).toHaveAttribute(
      'href',
      '/intake?services=website_design_development,leads_customer_management,scheduling_operations'
    )
    expect(screen.queryByText(/free (assessment|review|audit)/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/workflow diagnostic/i)).not.toBeInTheDocument()
  }, 10000)

  it('keeps published platform plans, trial controls, and checkout entry', async () => {
    const user = userEvent.setup()
    renderPricing()
    expect(screen.getByRole('heading', { name: /platform plans/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /^starter$/i })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: /^growth$/i })).toBeInTheDocument()
    expect(screen.getByText('$49')).toBeInTheDocument()
    expect(screen.getAllByRole('button', { name: /start free trial/i }).length).toBeGreaterThan(0)
    expect(screen.getByText('$99')).toBeInTheDocument()
    expect(screen.getByText(/20,000 AI responses per month/i)).toBeInTheDocument()
    expect(screen.getByText(/50,000 emails\/month/i)).toBeInTheDocument()
    expect(screen.getByText(/\$125, \$250, or \$500 per month/i)).toBeInTheDocument()
    expect(screen.queryByText(/unlimited ai/i)).not.toBeInTheDocument()
    expect(screen.queryByText('Phone support')).not.toBeInTheDocument()
    expect(screen.queryByText(/white-label/i)).not.toBeInTheDocument()
    expect(
      screen.getByText(/Phone support, training, custom integrations, and dedicated support are scoped/i)
    ).toBeInTheDocument()
    await user.click(screen.getByRole('button', { name: /yearly/i }))
    expect(screen.queryByText('$49')).not.toBeInTheDocument()
    expect(screen.getByText('$1990')).toBeInTheDocument()
    expect(screen.queryByText(/guided/i)).not.toBeInTheDocument()
    expect(screen.getByText('User seats')).toBeInTheDocument()
    await user.click(screen.getAllByRole('button', { name: /start free trial/i })[0])
    expect(await screen.findByText('Signup page')).toBeInTheDocument()
  })
})
