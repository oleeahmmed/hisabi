from django.urls import include, path
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from api.views.core import (
    BillingConfigView,
    ProjectSettingsView,
    PublicBrandView,
    StoreSetupView,
    SubscriptionStatusView,
)
from api.views.dashboard import ShopDashboardView
from api.views.accounts import (
    BusinessTypeViewSet,
    MeView,
    RegisterView,
    ShopSubscriptionViewSet,
    SubscriptionPlanViewSet,
    TenantInfoView,
    UserPermissionsView,
)
from api.views.subscription_renewal import (
    AdminSubscriptionPlanViewSet,
    PaymentTutorialView,
    SubscriptionRenewalRequestViewSet,
)
from api.views.admin_system import AdminShopViewSet, AdminSystemUserViewSet
from api.views.wallet import (
    CreditAddRequestViewSet,
    WalletBuySMSView,
    WalletLedgerView,
    WalletOverviewView,
    WalletSubscribeView,
)
from api.views.commerce import (
    DueCollectionViewSet,
    ProductSampleViewSet,
    PurchaseReturnViewSet,
    PurchaseViewSet,
    SaleReturnViewSet,
    SaleViewSet,
    SupplierPaymentViewSet,
)
from api.views.inventory import ProductCategoryViewSet, ProductViewSet, StockMovementViewSet, UnitViewSet
from api.views.installments import (
    InstallmentCollectionViewSet,
    InstallmentContractViewSet,
    InstallmentDateRequestViewSet,
    InstallmentPaymentViewSet,
    InstallmentTermsViewSet,
    StaffCustomerAssignmentViewSet,
)
from api.views.advances import AdvanceFeeTypeViewSet, AdvanceTransactionViewSet
from api.views.banks import BankAccountViewSet, BankTransactionViewSet
from api.views.loans_section import (
    CreditGivenViewSet,
    DebtorViewSet,
    LenderViewSet,
    LoanReceivedViewSet,
)
from api.views.sms_billing import BillSummaryView, SMSBroadcastRequestViewSet, SMSWalletViewSet
from api.views.reports_section import (
    DailyAccountReportView,
    DueCollectionReportView,
    GrossProfitReportView,
    IncomeExpenseSectorReportView,
    LedgerReportView,
    NetProfitReportView,
    ProductLedgerReportView,
    ProductPurchaseSalesReportView,
    ProductSalesReportView,
    StockByProductReportView,
    StockReportView,
    UserCollectionReportView,
    UserSalesReportView,
    UserSalesSummaryView,
)
from api.views.additional_reports import (
    CustomerLedgerReportView,
    InstallmentProfitReportView,
    PurchaseDueReportView,
    SupplierLedgerReportView,
)
from api.views.expenses_section import (
    CashDepositCategoryViewSet,
    CashDepositEntryViewSet,
    ExpenseCategoryViewSet,
    ExpenseRecordViewSet,
    IncomeExpenseSectorViewSet,
    IncomeExpenseTransactionViewSet,
    OpeningCashEntryViewSet,
    OwnerTransactionViewSet,
)
from api.views.onboarding import ShopModulesView, SignupView
from api.views.operations import (
    CashAccountViewSet,
    DailySheetViewSet,
    ProfitLossSnapshotViewSet,
)
from api.views.parties import CustomerViewSet, GuarantorViewSet, StaffViewSet, SupplierViewSet
from api.views.setup import (
    AreaViewSet,
    BatchMasterViewSet,
    DesignationPermissionViewSet,
    ProductBarcodeViewSet,
    ServiceRequestViewSet,
    StaffDesignationViewSet,
    VATProfileViewSet,
)

router = DefaultRouter()
router.register('business-types', BusinessTypeViewSet, basename='business-type')
router.register('subscription-plans', SubscriptionPlanViewSet, basename='subscription-plan')
router.register('admin/subscription-plans', AdminSubscriptionPlanViewSet, basename='admin-subscription-plan')
router.register('admin/system-users', AdminSystemUserViewSet, basename='admin-system-user')
router.register('admin/shops', AdminShopViewSet, basename='admin-shop')
router.register('credit-requests', CreditAddRequestViewSet, basename='credit-request')
router.register('subscriptions', ShopSubscriptionViewSet, basename='subscription')
router.register(
    'subscription-renewal-requests',
    SubscriptionRenewalRequestViewSet,
    basename='subscription-renewal-request',
)
router.register('staff-designations', StaffDesignationViewSet, basename='staff-designation')
router.register('designation-permissions', DesignationPermissionViewSet, basename='designation-permission')
router.register('service-requests', ServiceRequestViewSet, basename='service-request')
router.register('areas', AreaViewSet, basename='area')
router.register('batch-masters', BatchMasterViewSet, basename='batch-master')
router.register('vat-profiles', VATProfileViewSet, basename='vat-profile')
router.register('product-barcodes', ProductBarcodeViewSet, basename='product-barcode')
router.register('customers', CustomerViewSet, basename='customer')
router.register('suppliers', SupplierViewSet, basename='supplier')
router.register('staff', StaffViewSet, basename='staff')
router.register('guarantors', GuarantorViewSet, basename='guarantor')
router.register('product-categories', ProductCategoryViewSet, basename='product-category')
router.register('units', UnitViewSet, basename='unit')
router.register('products', ProductViewSet, basename='product')
router.register('stock-movements', StockMovementViewSet, basename='stock-movement')
router.register('purchase-returns', PurchaseReturnViewSet, basename='purchase-return')
router.register('purchases', PurchaseViewSet, basename='purchase')
router.register('sale-returns', SaleReturnViewSet, basename='sale-return')
router.register('product-samples', ProductSampleViewSet, basename='product-sample')
router.register('sales', SaleViewSet, basename='sale')
router.register('due-collections', DueCollectionViewSet, basename='due-collection')
router.register('supplier-payments', SupplierPaymentViewSet, basename='supplier-payment')
router.register('expense-categories', ExpenseCategoryViewSet, basename='expense-category')
router.register('expenses', ExpenseRecordViewSet, basename='expense')
router.register('income-expense-sectors', IncomeExpenseSectorViewSet, basename='income-expense-sector')
router.register('income-expense-transactions', IncomeExpenseTransactionViewSet, basename='income-expense-transaction')
router.register('cash-deposit-categories', CashDepositCategoryViewSet, basename='cash-deposit-category')
router.register('cash-deposit-entries', CashDepositEntryViewSet, basename='cash-deposit-entry')
router.register('owner-transactions', OwnerTransactionViewSet, basename='owner-transaction')
router.register('opening-cash-entries', OpeningCashEntryViewSet, basename='opening-cash-entry')
router.register('cash-accounts', CashAccountViewSet, basename='cash-account')
router.register('daily-sheets', DailySheetViewSet, basename='daily-sheet')
router.register('profit-loss', ProfitLossSnapshotViewSet, basename='profit-loss')
router.register('installment-contracts', InstallmentContractViewSet, basename='installment-contract')
router.register('installment-payments', InstallmentPaymentViewSet, basename='installment-payment')
router.register('installment-collections', InstallmentCollectionViewSet, basename='installment-collection')
router.register('installment-terms', InstallmentTermsViewSet, basename='installment-terms')
router.register('staff-customer-assignments', StaffCustomerAssignmentViewSet, basename='staff-customer-assignment')
router.register('installment-date-requests', InstallmentDateRequestViewSet, basename='installment-date-request')
router.register('advance-transactions', AdvanceTransactionViewSet, basename='advance-transaction')
router.register('advance-fee-types', AdvanceFeeTypeViewSet, basename='advance-fee-type')
router.register('bank-accounts', BankAccountViewSet, basename='bank-account')
router.register('bank-transactions', BankTransactionViewSet, basename='bank-transaction')
router.register('lenders', LenderViewSet, basename='lender')
router.register('loans-received', LoanReceivedViewSet, basename='loan-received')
router.register('debtors', DebtorViewSet, basename='debtor')
router.register('credits-given', CreditGivenViewSet, basename='credit-given')
router.register('sms-wallet', SMSWalletViewSet, basename='sms-wallet')
router.register('sms-requests', SMSBroadcastRequestViewSet, basename='sms-request')

urlpatterns = [
    path('auth/token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/signup/', SignupView.as_view(), name='signup'),
    path('auth/me/', MeView.as_view(), name='me'),
    path('auth/permissions/', UserPermissionsView.as_view(), name='user-permissions'),
    path('tenant/', TenantInfoView.as_view(), name='tenant-info'),
    path('store-setup/', StoreSetupView.as_view(), name='store-setup'),
    path('project-settings/', ProjectSettingsView.as_view(), name='project-settings'),
    path('public-brand/', PublicBrandView.as_view(), name='public-brand'),
    path('billing-config/', BillingConfigView.as_view(), name='billing-config'),
    path('payment-tutorial/', PaymentTutorialView.as_view(), name='payment-tutorial'),
    path('subscription-status/', SubscriptionStatusView.as_view(), name='subscription-status'),
    path('shop-modules/', ShopModulesView.as_view(), name='shop-modules'),
    path('wallet/', WalletOverviewView.as_view(), name='wallet-overview'),
    path('wallet/subscribe/', WalletSubscribeView.as_view(), name='wallet-subscribe'),
    path('wallet/buy-sms/', WalletBuySMSView.as_view(), name='wallet-buy-sms'),
    path('wallet/ledger/', WalletLedgerView.as_view(), name='wallet-ledger'),
    path('bill-summary/', BillSummaryView.as_view(), name='bill-summary'),
    path('dashboard/', ShopDashboardView.as_view(), name='shop-dashboard'),
    path('reports/income-expense/', IncomeExpenseSectorReportView.as_view(), name='report-income-expense'),
    path('reports/stock/', StockReportView.as_view(), name='report-stock'),
    path('reports/stock-by-product/', StockByProductReportView.as_view(), name='report-stock-by-product'),
    path('reports/product-ledger/', ProductLedgerReportView.as_view(), name='report-product-ledger'),
    path('reports/gross-profit/', GrossProfitReportView.as_view(), name='report-gross-profit'),
    path('reports/net-profit/', NetProfitReportView.as_view(), name='report-net-profit'),
    path('reports/ledger/', LedgerReportView.as_view(), name='report-ledger'),
    path('reports/product-purchase-sales/', ProductPurchaseSalesReportView.as_view(), name='report-product-purchase-sales'),
    path('reports/daily-account/', DailyAccountReportView.as_view(), name='report-daily-account'),
    path('reports/product-sales/', ProductSalesReportView.as_view(), name='report-product-sales'),
    path('reports/due-collection/', DueCollectionReportView.as_view(), name='report-due-collection'),
    path('reports/user-sales/', UserSalesReportView.as_view(), name='report-user-sales'),
    path('reports/user-sales-summary/', UserSalesSummaryView.as_view(), name='report-user-sales-summary'),
    path('reports/user-collection/', UserCollectionReportView.as_view(), name='report-user-collection'),
    path('reports/installment-profit/', InstallmentProfitReportView.as_view(), name='report-installment-profit'),
    path('reports/purchase-due/', PurchaseDueReportView.as_view(), name='report-purchase-due'),
    path('reports/customer-ledger/', CustomerLedgerReportView.as_view(), name='report-customer-ledger'),
    path('reports/supplier-ledger/', SupplierLedgerReportView.as_view(), name='report-supplier-ledger'),
    path('', include(router.urls)),
]
