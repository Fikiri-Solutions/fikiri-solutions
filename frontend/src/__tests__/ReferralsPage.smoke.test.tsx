import { describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { HelmetProvider } from 'react-helmet-async'
import { render, screen, within } from '@testing-library/react'
import ReferralsPage from '../pages/ReferralsPage'
import { Contact } from '../pages/Contact'

vi.mock('../components/MarketingChatWidget', () => ({
  MarketingChatWidget: () => null,
}))

vi.mock('../components/radiant/Navbar', () => ({
  Navbar: () => <nav data-testid="navbar">Navbar</nav>,
}))

vi.mock('../components/radiant', async () => {
  const actual = await vi.importActual<typeof import('../components/radiant')>('../components/radiant')
  return {
    ...actual,
    Navbar: () => <nav data-testid="navbar">Navbar</nav>,
    MarketingBackdrop: () => null,
  }
})

function renderAt(path: string) {
  return render(
    <HelmetProvider>
      <MemoryRouter initialEntries={[path]}>
        <Routes>
          <Route path="/referrals" element={<ReferralsPage />} />
          <Route path="/contact" element={<Contact />} />
        </Routes>
      </MemoryRouter>
    </HelmetProvider>
  )
}

describe('Referrals page', () => {
  it('shows both rewards, the agreement examples, and the introduce path', () => {
    renderAt('/referrals')

    expect(screen.getByRole('heading', { level: 1 })).toHaveTextContent(/reward you when it closes/i)
    expect(screen.getByText('Cash reward')).toBeInTheDocument()
    expect(screen.getByText('Maintenance reward')).toBeInTheDocument()

    const table = screen.getByRole('table')
    const row = within(table).getByText('$1,700').closest('tr') as HTMLElement
    expect(within(row).getByText('$136')).toBeInTheDocument()
    expect(within(row).getByText('$170')).toBeInTheDocument()

    expect(screen.getByText(/paid in full/i)).toBeInTheDocument()
    expect(screen.getByText(/agreed to hear from us/i)).toBeInTheDocument()
    expect(screen.queryByRole('list', { name: /step/i })).toBeNull()

    const links = screen.getAllByRole('link', { name: 'Introduce a business' })
    links.forEach((link) => expect(link).toHaveAttribute('href', '/contact?topic=referral'))
  })

  it('prefills the contact form for a referral', () => {
    renderAt('/contact?topic=referral')

    expect(screen.getByLabelText(/subject/i)).toHaveValue('Referral introduction')
    expect((screen.getByLabelText(/message/i) as HTMLTextAreaElement).value).toMatch(/^Business referred:/)
  })

  it('leaves the normal contact form empty', () => {
    renderAt('/contact')

    expect(screen.getByLabelText(/subject/i)).toHaveValue('')
    expect(screen.getByLabelText(/message/i)).toHaveValue('')
  })
})
