# Ecommerce Build Skeleton

Frontend:
- Next.js
- TypeScript
- Tailwind
- shadcn/ui
- Radix
- Lucide
- Motion
- Embla

Commerce:
- Medusa
- PostgreSQL

Integrations:
- Stripe
- Shipping provider
- Marketplace sync as needed
- Client-controlled media storage

Rules:
- Marketplace is not the sole source of truth.
- Direct checkout must not depend on Etsy/Amazon/etc. being online.
- Product media should ultimately live in client-controlled storage.
- Payment webhooks must be idempotent.
- Shipping labels should be purchased after a paid order/fulfillment step, not at cart creation.
