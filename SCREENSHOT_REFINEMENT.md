# স্ক্রিনশট রিফাইনমেন্ট গাইড

হিসাব খাতা লগইন后的 ড্যাশবোর্ড স্ক্রিনশট পাওয়ার পর নিচের তথ্য যাচাই করে models আপডেট করুন।

## প্রয়োজনীয় স্ক্রিনশট

1. **Main sidebar/menu** — সব module name
2. **কিস্তি/মোবাইল entry form** — field list
3. **Report page** — filter fields

## যাচাই তালিকা

- [ ] Menu item → Django app mapping
- [ ] Extra form fields per module
- [ ] Report filter → model field mapping
- [ ] Business-type specific models (ডিস, রেন্ট, আড়ৎদার)

## বর্তমান অবস্থা

Models তৈরি হয়েছে public documentation ও `masum_telecom4.html` থেকে।
স্ক্রিনশট পাঠালে এই ফাইল আপডেট করে missing models/fields যোগ করা হবে।

## ফর্ম → সকল রেকর্ড প্যানেল ম্যাপিং

প্রতিটি ফর্মে **সকল রেকর্ড** বাটন (`HKPage.mountFormRecordsPanel`) যোগ করা হয়েছে। ক্লিক করলে নিচের API থেকে ডেটা লোড হয়।

| ফর্ম টেমপ্লেট | API | ফিল্টার |
|---------------|-----|---------|
| area_form | `areas/` | status |
| unit_form | `units/` | dates |
| batch_form | `batch-masters/` | status |
| category_form | `product-categories/` | dates |
| barcode_form | `product-barcodes/` | status |
| vat_form | `vat-profiles/` | dates |
| staff_form | `staff/` | dates |
| staff_designations | `staff-designations/` | dates |
| service_request | `service-requests/` | dates, status |
| expense_categories | `expense-categories/` | dates, status, summary |
| cash_deposit_categories | `cash-deposit-categories/` | dates |
| income_expense_sectors | `income-expense-sectors/` | dates, totals |
| opening_cash | `opening-cash-entries/` | dates, total |
| product_sample | `product-samples/` | dates |
| customer_form | `customers/` | dates, area, status |
| product_form | `products/` | category, status |
| supplier_form | `suppliers/` | dates, status |
| lender_form | `lenders/` | dates |
| debtor_form | `debtors/` | dates |
| bank_account_form | `bank-accounts/` | status |
| staff_permissions | `designation-permissions/` | dates |
| advance_collect_form | `advance-transactions/` (collection) | dates, area, summary |
| advance_fee_form | `advance-transactions/` | dates, fee type |
| expense_entry | `expenses/` | dates, category, summary |
| owner_transaction_form | `owner-transactions/` | dates, summary |
| bank_transaction_form | `bank-transactions/` | dates |
| loan_receive_form | `loans-received/` | dates |
| credit_give_form | `credits-given/` | dates |
| sms_request | `sms-requests/` | dates |
| installment_date_request | `installment-date-requests/` | dates |
| sale_form | `sales/` | dates, payment_type |
| purchase_form | `purchases/` | dates |
| installment_sale_form | `installment-contracts/` | dates |
| installment_form | `installment-contracts/` | dates, form_type |

**সহায়ক ফাইল:** `static/ui/hk-page.js` → `mountFormRecordsPanel()`, `static/ui/hk-classic.css` → `.hk-records-panel`

আলাদা লিস্ট পেজ (`/customers/`, `/sales/receipts/` ইত্যাদি) ও `/reports/` সেকশন অপরিবর্তিত আছে।
