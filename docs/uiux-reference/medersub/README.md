# Medersub UI/UX reference screenshots

Captured from the live Medersub platform on 2026-12-31 using the dedicated QA account `test@medersub.com`. These screenshots are reference material for the first selectable Django VTU theme; they are not Django templates and do not define Django backend behavior.

## Capture safety
- No purchases, deposits, transfers, withdrawals, or account changes were made during screenshot capture.
- The test account's virtual bank account number was blurred where it appeared.
- Personal and financial values in admin screenshots were blurred to keep the repository reference focused on layout and UI structure.

## Public page

| Page | Live route | Screenshot |
|---|---|---|
| public-landing | `/` | [public-landing.jpg](public-landing.jpg) |

## Customer-facing pages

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

## Admin pages

| Page | Live route | Screenshot |
|---|---|---|
| admin-overview | `/admin` | [admin-overview.jpg](admin-overview.jpg) |
| admin-users | `/admin/users` | [admin-users.jpg](admin-users.jpg) |
| admin-telegram | `/admin/telegram-users` | [admin-telegram.jpg](admin-telegram.jpg) |
| admin-rewards | `/admin/rewards` | [admin-rewards.jpg](admin-rewards.jpg) |
| admin-services | `/admin/services` | [admin-services.jpg](admin-services.jpg) |
| admin-transactions | `/admin/transactions` | [admin-transactions.jpg](admin-transactions.jpg) |
| admin-wallet-adjustments | `/admin/wallet-adjustments` | [admin-wallet-adjustments.jpg](admin-wallet-adjustments.jpg) |
| admin-billstack | `/admin/settings/billstack` | [admin-billstack.jpg](admin-billstack.jpg) |
| admin-supplier-prices | `/admin/supplier-prices` | [admin-supplier-prices.jpg](admin-supplier-prices.jpg) |
| admin-ahm7-orders | `/admin/ahm7/orders` | [admin-ahm7-orders.jpg](admin-ahm7-orders.jpg) |
| admin-settings | `/admin/settings` | [admin-settings.jpg](admin-settings.jpg) |
| admin-ahm7-setup | `/admin/ahm7` | [admin-ahm7-setup.jpg](admin-ahm7-setup.jpg) |
| admin-fund-user-404 (route returned 404) | `/admin/users/fund` | [admin-fund-user-404.jpg](admin-fund-user-404.jpg) |

## Intended use in Django VTU
Use these images to study page hierarchy, mobile navigation, cards, service flows, forms, empty states, admin information architecture, and visual consistency. Build a separate selectable Django theme using the existing Django views and business logic. Do not copy Medersub user data, credentials, payment details, balances, or provider integrations.