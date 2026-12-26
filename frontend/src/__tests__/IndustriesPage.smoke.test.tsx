import { describe, expect, it, vi } from 'vitest'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { HelmetProvider } from 'react-helmet-async'
import { render, screen } from '@testing-library/react'
import IndustriesPage from '../pages/IndustriesPage'
import { ScrollToTop } from '../components/ScrollToTop'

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
        <ScrollToTop />
        <Routes>
          <Route path="/" element={<div>Homepage</div>} />
          <Route path="/industries" element={<IndustriesPage />} />
          <Route path="/intake" element={<div>Intake page</div>} />
        </Routes>
      </MemoryRouter>
    </HelmetProvider>
  )
}

describe('Industries page', () => {
  it('renders the industry cards on /industries', () => {
    renderAt('/industries')
    expect(
      screen.getByRole('heading', {
        name: /the same kinds of problems show up in different businesses/i,
      })
    ).toBeInTheDocument()
    expect(screen.getByRole('img', { name: /automotive & repair photo/i })).toHaveAttribute(
      'src',
      expect.stringContaining('landing-industry-automotive.jpg')
    )
    expect(screen.getByRole('img', { name: /enterprise technology & it screen/i })).toHaveAttribute(
      'src',
      expect.stringContaining('landing-industry-enterprise-systems.jpg')
    )
    expect(screen.getByRole('link', { name: /landscaping workflow notes/i })).toHaveAttribute(
      'href',
      '/industries/landscaping'
    )
    expect(
      screen.getAllByRole('link', { name: /discuss your project/i }).some((el) => el.getAttribute('href') === '/intake')
    ).toBe(true)
  })

  it('sends the old homepage industries hash to /industries', () => {
    renderAt('/#industries')
    expect(
      screen.getByRole('heading', {
        name: /the same kinds of problems show up in different businesses/i,
      })
    ).toBeInTheDocument()
    expect(screen.queryByText('Homepage')).not.toBeInTheDocument()
  })

  it('leaves other homepage hashes on the homepage', () => {
    renderAt('/#services')
    expect(screen.getByText('Homepage')).toBeInTheDocument()
    expect(
      screen.queryByRole('heading', {
        name: /the same kinds of problems show up in different businesses/i,
      })
    ).not.toBeInTheDocument()
  })
})
