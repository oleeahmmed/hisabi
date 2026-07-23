from django.conf import settings
from django.views.generic import RedirectView, TemplateView


class BasePageView(TemplateView):
    """HTML only — সব ডেটা API থেকে লোড হয়।"""

    page_id = ''

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx['page_id'] = self.page_id or self.template_name.replace('web/', '').replace('.html', '').replace('/', '_')
        return ctx


class HomeView(BasePageView):
    template_name = 'web/home.html'


class LoginView(BasePageView):
    template_name = 'web/login.html'


class RegisterView(BasePageView):
    template_name = 'web/register.html'
    page_id = 'register'


class ModulesSetupView(BasePageView):
    template_name = 'web/modules_setup.html'
    page_id = 'modules_setup'


class DashboardView(BasePageView):
    template_name = 'web/dashboard.html'
    page_id = 'dashboard'


class CustomerListView(RedirectView):
    """লিস্ট আলাদা পেজ নয় — ক্রেতা ফর্ম + records panel।"""
    pattern_name = 'web:customer_form'
    permanent = False


class CustomerFormView(BasePageView):
    template_name = 'web/customer_form.html'
    page_id = 'customer_form'


class SaleFormView(BasePageView):
    template_name = 'web/sale_form.html'
    page_id = 'sale_form'


class SaleDueView(BasePageView):
    template_name = 'web/sale_due.html'
    page_id = 'sale_due'


class SaleReceiptListView(RedirectView):
    """লিস্ট আলাদা পেজ নয় — বিক্রয় ফর্ম + records panel।"""
    pattern_name = 'web:sale_form'
    permanent = False
    query_string = False

    def get_redirect_url(self, *args, **kwargs):
        url = super().get_redirect_url(*args, **kwargs)
        return f'{url}?records=1' if url else url


class SaleReturnReportView(BasePageView):
    template_name = 'web/sale_return_report.html'
    page_id = 'sale_returns'


class ProductSampleView(BasePageView):
    template_name = 'web/product_sample.html'
    page_id = 'product_sample'


class SaleDueSmsView(BasePageView):
    template_name = 'web/sale_due_sms.html'
    page_id = 'sale_due_sms'


class SaleListView(RedirectView):
    pattern_name = 'web:sale_form'
    permanent = False

    def get_redirect_url(self, *args, **kwargs):
        url = super().get_redirect_url(*args, **kwargs)
        return f'{url}?records=1' if url else url


class ProductListView(RedirectView):
    """লিস্ট আলাদা পেজ নয় — পণ্য ফর্ম + records panel।"""
    pattern_name = 'web:product_form'
    permanent = False


class SupplierListView(RedirectView):
    """লিস্ট আলাদা পেজ নয় — সরবরাহকারী ফর্ম + records panel।"""
    pattern_name = 'web:supplier_form'
    permanent = False


class SupplierFormView(BasePageView):
    template_name = 'web/supplier_form.html'
    page_id = 'supplier_form'


class PurchaseFormView(BasePageView):
    template_name = 'web/purchase_form.html'
    page_id = 'purchase_form'


class PurchaseDueView(BasePageView):
    template_name = 'web/purchase_due.html'
    page_id = 'purchase_due'


class PurchaseReturnReportView(BasePageView):
    template_name = 'web/purchase_return_report.html'
    page_id = 'purchase_returns'


class PurchaseListView(RedirectView):
    """লিস্ট আলাদা পেজ নয় — ক্রয় ফর্ম + records panel।"""
    pattern_name = 'web:purchase_form'
    permanent = False

    def get_redirect_url(self, *args, **kwargs):
        url = super().get_redirect_url(*args, **kwargs)
        return f'{url}?records=1' if url else url


class InstallmentListView(BasePageView):
    template_name = 'web/installments.html'
    page_id = 'installments'


class InstallmentFormView(BasePageView):
    template_name = 'web/installment_form.html'
    page_id = 'installment_form'


class InstallmentSaleFormView(BasePageView):
    """কিস্তিতে পণ্য বিক্রয় ফরম (ছবি-২ স্টাইল)।"""
    template_name = 'web/installment_sale_form.html'
    page_id = 'installment_sale'


class InstallmentSaleDetailView(BasePageView):
    """কিস্তিতে পণ্য বিক্রয় — লাইন বিস্তারিত (ছবি-৩)।"""
    template_name = 'web/installment_sale_detail.html'
    page_id = 'installment_sale_detail'


class InstallmentProductSaleFormView(BasePageView):
    """স্টক-লিংকড পণ্য লাইনসহ কিস্তি বিক্রয় (legacy/advanced)।"""
    template_name = 'web/installment_sale_form.html'
    page_id = 'installment_product_sale'


class InstallmentCustomerReportView(BasePageView):
    template_name = 'web/installment_customer_report.html'
    page_id = 'installment_customer_report'


class InstallmentCollectView(BasePageView):
    template_name = 'web/installment_collect.html'
    page_id = 'installment_collect'


class InstallmentManageView(BasePageView):
    template_name = 'web/installment_manage.html'
    page_id = 'installment_manage'


class InstallmentStaffCustomersView(BasePageView):
    template_name = 'web/installment_staff_customers.html'
    page_id = 'installment_staff_customers'


class InstallmentTodayView(BasePageView):
    template_name = 'web/installment_today.html'
    page_id = 'installment_today'


class InstallmentDueDatesView(BasePageView):
    template_name = 'web/installment_due_dates.html'
    page_id = 'installment_due_dates'


class InstallmentContractReportView(BasePageView):
    template_name = 'web/installment_contract_report.html'
    page_id = 'installment_contract_report'


class InstallmentPaidReportView(BasePageView):
    template_name = 'web/installment_paid_report.html'
    page_id = 'installment_paid_report'


class InstallmentDateRequestView(BasePageView):
    template_name = 'web/installment_date_request.html'
    page_id = 'installment_date_request'


class InstallmentDateRequestsView(BasePageView):
    template_name = 'web/installment_date_requests.html'
    page_id = 'installment_date_requests'


class InstallmentProfitReportView(BasePageView):
    template_name = 'web/installment_profit_report.html'
    page_id = 'installment_profit_report'


class AdvanceCollectView(BasePageView):
    template_name = 'web/advance_collect_form.html'
    page_id = 'advance_collect'


class AdvanceListView(BasePageView):
    template_name = 'web/advance_list.html'
    page_id = 'advances'


class AdvanceTransactionReportView(BasePageView):
    template_name = 'web/advance_transaction_report.html'
    page_id = 'advance_report'


class AdvanceFeeCollectView(BasePageView):
    template_name = 'web/advance_fee_form.html'
    page_id = 'advance_fee_collect'


class AdvanceFeeListView(BasePageView):
    template_name = 'web/advance_fee_list.html'
    page_id = 'advance_fees'


class BankAccountFormView(BasePageView):
    template_name = 'web/bank_account_form.html'
    page_id = 'bank_account'


class BankAccountListView(BasePageView):
    template_name = 'web/bank_accounts_list.html'
    page_id = 'bank_accounts'


class BankTransactionFormView(BasePageView):
    template_name = 'web/bank_transaction_form.html'
    page_id = 'bank_transaction'


class BankBalanceListView(BasePageView):
    template_name = 'web/bank_balance_list.html'
    page_id = 'banks'


class LenderFormView(BasePageView):
    template_name = 'web/lender_form.html'
    page_id = 'lender_form'


class LenderListView(BasePageView):
    template_name = 'web/lender_list.html'
    page_id = 'lenders'


class LoanReceiveView(BasePageView):
    template_name = 'web/loan_receive_form.html'
    page_id = 'loan_receive'


class LoanManageView(BasePageView):
    template_name = 'web/loan_manage.html'
    page_id = 'loan_manage'


class DebtorFormView(BasePageView):
    template_name = 'web/debtor_form.html'
    page_id = 'debtor_form'


class DebtorListView(BasePageView):
    template_name = 'web/debtor_list.html'
    page_id = 'debtors'


class CreditGiveView(BasePageView):
    template_name = 'web/credit_give_form.html'
    page_id = 'credit_give'


class CreditManageView(BasePageView):
    template_name = 'web/credit_manage.html'
    page_id = 'credit_manage'


class SmsPurchaseView(BasePageView):
    template_name = 'web/sms_purchase.html'
    page_id = 'sms_purchase'


class SmsRequestView(BasePageView):
    template_name = 'web/sms_request.html'
    page_id = 'sms_request'


class SmsMessagesView(BasePageView):
    template_name = 'web/sms_messages.html'
    page_id = 'sms_messages'


class BillPaymentView(BasePageView):
    template_name = 'web/bill_payment.html'
    page_id = 'billing'


class BillBkashView(BasePageView):
    template_name = 'web/bill_bkash.html'
    page_id = 'billing_bkash'


class SubscriptionView(BasePageView):
    template_name = 'web/subscriptions.html'
    page_id = 'subscriptions'


class AdminSubscriptionManageView(BasePageView):
    template_name = 'web/admin_subscriptions.html'
    page_id = 'admin_subscriptions'


class AdminCreditsView(BasePageView):
    template_name = 'web/admin_credits.html'
    page_id = 'admin_credits'


class AdminServiceRequestsView(BasePageView):
    template_name = 'web/admin_service_requests.html'
    page_id = 'admin_service_requests'


class AdminSystemUsersView(BasePageView):
    template_name = 'web/admin_system_users.html'
    page_id = 'admin_system_users'


class AdminShopsView(BasePageView):
    template_name = 'web/admin_shops.html'
    page_id = 'admin_shops'


class UserProfilePageView(BasePageView):
    template_name = 'web/user_profile.html'
    page_id = 'user_profile'


class StoreSetupPageView(BasePageView):
    template_name = 'web/store_setup.html'
    page_id = 'store_setup'


class ProjectSetupPageView(BasePageView):
    template_name = 'web/project_setup.html'
    page_id = 'project_setup'


class ProjectSetupRedirectView(BasePageView):
    """পুরনো URL — ড্যাশবোর্ডের প্রজেক্ট সেটআপে রিডাইরেক্ট।"""

    def get(self, request, *args, **kwargs):
        from django.shortcuts import redirect
        return redirect('web:project_setup')


class ExpenseListView(BasePageView):
    template_name = 'web/expense_categories.html'
    page_id = 'expense_categories'


class ExpenseCategoryView(BasePageView):
    template_name = 'web/expense_categories.html'
    page_id = 'expense_categories'


class ExpenseEntryView(BasePageView):
    template_name = 'web/expense_entry.html'
    page_id = 'expense_entry'


class IncomeExpenseSectorView(BasePageView):
    template_name = 'web/income_expense_sectors.html'
    page_id = 'income_expense_sectors'


class CashDepositCategoryView(BasePageView):
    template_name = 'web/cash_deposit_categories.html'
    page_id = 'cash_deposit_categories'


class OwnerTransactionFormView(BasePageView):
    template_name = 'web/owner_transaction_form.html'
    page_id = 'owner_transaction'


class OwnerTransactionListView(BasePageView):
    template_name = 'web/owner_transaction_list.html'
    page_id = 'owner_transaction_list'


class OwnerTransactionReportView(BasePageView):
    template_name = 'web/owner_transaction_report.html'
    page_id = 'owner_transaction_report'


class SalaryReportView(BasePageView):
    template_name = 'web/salary_report.html'
    page_id = 'salary_report'


class OpeningCashView(BasePageView):
    template_name = 'web/opening_cash.html'
    page_id = 'opening_cash'


class ExpenseReportView(BasePageView):
    template_name = 'web/expense_report.html'
    page_id = 'expense_report'


class ReportView(BasePageView):
    template_name = 'web/reports.html'
    page_id = 'reports'


class ReportIncomeExpenseView(BasePageView):
    template_name = 'web/report_income_expense.html'
    page_id = 'report_income_expense'


class ReportStockView(BasePageView):
    template_name = 'web/report_stock.html'
    page_id = 'report_stock'


class ReportStockByProductView(BasePageView):
    template_name = 'web/report_stock_by_product.html'
    page_id = 'report_stock_by_product'


class ReportProductLedgerView(BasePageView):
    template_name = 'web/report_product_ledger.html'
    page_id = 'report_product_ledger'


class ReportGrossProfitView(BasePageView):
    template_name = 'web/report_gross_profit.html'
    page_id = 'report_gross_profit'


class ReportNetProfitView(BasePageView):
    template_name = 'web/report_net_profit.html'
    page_id = 'report_net_profit'


class ReportLedgerView(BasePageView):
    template_name = 'web/report_ledger.html'
    page_id = 'report_ledger'


class ReportProductPurchaseSalesView(BasePageView):
    template_name = 'web/report_product_purchase_sales.html'
    page_id = 'report_product_purchase_sales'


class ReportDailyAccountView(BasePageView):
    template_name = 'web/report_daily_account.html'
    page_id = 'report_daily_account'


class ReportStockAdjustmentView(BasePageView):
    template_name = 'web/report_stock_adjustment.html'
    page_id = 'report_stock_adjustment'


class ReportProductSalesView(BasePageView):
    template_name = 'web/report_product_sales.html'
    page_id = 'report_product_sales'


class ReportDueCollectionView(BasePageView):
    template_name = 'web/report_due_collection.html'
    page_id = 'report_due_collection'


class ReportUserSalesView(BasePageView):
    template_name = 'web/report_user_sales.html'
    page_id = 'report_user_sales'


class ReportUserSalesSummaryView(BasePageView):
    template_name = 'web/report_user_sales_summary.html'
    page_id = 'report_user_sales_summary'


class ReportUserCollectionView(BasePageView):
    template_name = 'web/report_user_collection.html'
    page_id = 'report_user_collection'


class ServiceRequestView(BasePageView):
    template_name = 'web/service_request.html'
    page_id = 'service_request'


class StaffDesignationView(BasePageView):
    template_name = 'web/staff_designations.html'
    page_id = 'staff_designation'


class StaffFormView(BasePageView):
    template_name = 'web/staff_form.html'
    page_id = 'staff_form'


class StaffPermissionsView(BasePageView):
    template_name = 'web/staff_permissions.html'
    page_id = 'staff_permissions'


class AreaFormView(BasePageView):
    template_name = 'web/area_form.html'
    page_id = 'area_form'


class UnitFormView(BasePageView):
    template_name = 'web/unit_form.html'
    page_id = 'unit_form'


class BatchFormView(BasePageView):
    template_name = 'web/batch_form.html'
    page_id = 'batch_form'


class CategoryFormView(BasePageView):
    template_name = 'web/category_form.html'
    page_id = 'category_form'


class BarcodeFormView(RedirectView):
    """বারকোড এখন পণ্য ফর্মের অংশ।"""
    pattern_name = 'web:product_form'
    permanent = False


class VATFormView(BasePageView):
    template_name = 'web/vat_form.html'
    page_id = 'vat_form'


class ProductFormView(BasePageView):
    template_name = 'web/product_form.html'
    page_id = 'product_form'
