# Medersub UI/UX reference screenshots

Captured on 2026-12-31 from the live Medersub platform using its QA customer account. These screenshots are visual references for the first selectable Django VTU theme; they are not Django templates and should not be copied as backend behavior.

## Capture safety
- No purchases, deposits, transfers, withdrawals, or account changes were made.
- The QA account's virtual bank account number was blurred in screenshots where it appeared.
- Screenshots represent the customer-facing experience. Admin-only pages are not included because the QA account has not yet been granted admin access.

## Screenshots

| Page | Live route | Screenshot |
|---|---|---|
| dashboard | `/dashboard` | [dashboard.jpg](dashboard.jpg) |
| digital-products | `/dashboard/digital-products` | [digital-products.jpg](digital-products.jpg) |
| digital-orders | `/dashboard/digital-products/orders` | [digital-orders.jpg](digital-orders.jpg) |
| transactions | `/dashboard/history` | [transactions.jpg](transactions.jpg) |
| profile | `/dashboard/profile` | [profile.jpg](profile.jpg) |
| settings | `/dashboard/settings` | [settings.jpg](settings.jpg) |
| fund-wallet | `/dashboard/fund` | [fund-wallet.jpg](fund-wallet.jpg) |
| airtime | `/dashboard/airtime` | [airtime.jpg](airtime.jpg) |
| data | `/dashboard/data` | [data.jpg](data.jpg) |
| recharge-pin | `/dashboard/recharge-pin` | [recharge-pin.jpg](recharge-pin.jpg) |
| tv-cable | `/dashboard/cable` | [tv-cable.jpg](tv-cable.jpg) |
| electricity | `/dashboard/electricity` | [electricity.jpg](electricity.jpg) |
| education | `/dashboard/education` | [education.jpg](education.jpg) |
| digital-capcut | `/dashboard/digital-products?search=CapCut` | [digital-capcut.jpg](digital-capcut.jpg) |
| digital-gemini | `/dashboard/digital-products?search=Gemini` | [digital-gemini.jpg](digital-gemini.jpg) |
| digital-gpt | `/dashboard/digital-products?search=GPT` | [digital-gpt.jpg](digital-gpt.jpg) |
| digital-claude | `/dashboard/digital-products?search=Claude` | [digital-claude.jpg](digital-claude.jpg) |
| digital-canva | `/dashboard/digital-products?search=Canva` | [digital-canva.jpg](digital-canva.jpg) |
| digital-pro-accounts | `/dashboard/digital-products?search=Pro` | [digital-pro-accounts.jpg](digital-pro-accounts.jpg) |
| digital-microsoft-365 | `/dashboard/digital-products?search=Microsoft` | [digital-microsoft-365.jpg](digital-microsoft-365.jpg) |

## Intended use in Django VTU
Use these images to study page hierarchy, mobile layout, navigation, cards, service flows, forms, empty states, and visual consistency. Build a distinct selectable Django theme using the project's existing Django views and business logic; do not copy Medersub's data, credentials, payment details, or provider integrations.