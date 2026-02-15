import requests
import sys
from datetime import datetime
import json

class CyberXAPITester:
    def __init__(self, base_url="https://cyberx-calls-staging.preview.emergentagent.com/api"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.results = []
        self.auth_token = None
        self.user_id = None

    def run_test(self, name, method, endpoint, expected_status, data=None, params=None, auth_required=False):
        """Run a single API test"""
        url = f"{self.base_url}/{endpoint}"
        headers = {'Content-Type': 'application/json'}
        
        if auth_required and self.auth_token:
            headers['Authorization'] = f'Bearer {self.auth_token}'

        self.tests_run += 1
        print(f"\n🔍 Testing {name}...")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=params, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                self.tests_passed += 1
                print(f"✅ Passed - Status: {response.status_code}")
                try:
                    response_data = response.json() if response.content else {}
                    self.results.append({
                        "test": name,
                        "status": "PASS",
                        "status_code": response.status_code,
                        "response_sample": str(response_data)[:200] if response_data else "No response body"
                    })
                except:
                    self.results.append({
                        "test": name,
                        "status": "PASS",
                        "status_code": response.status_code,
                        "response_sample": "Non-JSON response"
                    })
                return True, response
            else:
                print(f"❌ Failed - Expected {expected_status}, got {response.status_code}")
                try:
                    error_text = response.text if response.content else "No error message"
                except:
                    error_text = "Could not read response"
                self.results.append({
                    "test": name,
                    "status": "FAIL",
                    "status_code": response.status_code,
                    "expected": expected_status,
                    "error": error_text[:200]
                })
                return False, response

        except requests.exceptions.RequestException as e:
            print(f"❌ Failed - Network/Request Error: {str(e)}")
            self.results.append({
                "test": name,
                "status": "FAIL",
                "error": f"Request failed: {str(e)}"
            })
            return False, None
        except Exception as e:
            print(f"❌ Failed - Unexpected Error: {str(e)}")
            self.results.append({
                "test": name,
                "status": "FAIL",
                "error": f"Unexpected error: {str(e)}"
            })
            return False, None

    def test_api_root(self):
        """Test API root endpoint"""
        success, response = self.run_test(
            "API Root",
            "GET",
            "",
            200
        )
        if success:
            try:
                data = response.json()
                if "message" in data:
                    print(f"   📝 API Message: {data['message']}")
                    return True
            except:
                pass
        return success

    def test_stats(self):
        """Test stats endpoint"""
        success, response = self.run_test(
            "Stats Endpoint",
            "GET",
            "stats",
            200
        )
        if success:
            try:
                data = response.json()
                stats = ["total_routes", "total_countries", "active_customers", "uptime"]
                missing = [s for s in stats if s not in data]
                if not missing:
                    print(f"   📊 Stats: Routes={data.get('total_routes')}, Countries={data.get('total_countries')}")
                else:
                    print(f"   ⚠️  Missing stats fields: {missing}")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_countries(self):
        """Test countries endpoint"""
        success, response = self.run_test(
            "Countries List",
            "GET",
            "countries",
            200
        )
        if success:
            try:
                data = response.json()
                countries = data.get('countries', [])
                if countries:
                    print(f"   🌍 Found {len(countries)} countries")
                    # Test first few countries have required fields
                    sample = countries[:3]
                    for country in sample:
                        if 'iso' not in country or 'name' not in country:
                            print(f"   ⚠️  Country missing required fields: {country}")
                            break
                else:
                    print("   ⚠️  No countries found")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_basic(self):
        """Test rates endpoint without filters"""
        success, response = self.run_test(
            "Rates Basic Query",
            "GET",
            "rates",
            200
        )
        if success:
            try:
                data = response.json()
                rates_data = data.get('data', [])
                total = data.get('total', 0)
                print(f"   📞 Found {len(rates_data)} rates (total: {total})")
                if rates_data:
                    # Check first rate structure
                    first_rate = rates_data[0]
                    required_fields = ['prefix', 'route_name', 'rate', 'iso']
                    missing = [f for f in required_fields if f not in first_rate]
                    if missing:
                        print(f"   ⚠️  Rate missing fields: {missing}")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_search(self):
        """Test rates with search parameter"""
        success, response = self.run_test(
            "Rates Search Query",
            "GET",
            "rates",
            200,
            params={'search': 'United', 'page_size': 10}
        )
        if success:
            try:
                data = response.json()
                rates_data = data.get('data', [])
                print(f"   🔍 Search results: {len(rates_data)} rates")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_download(self):
        """Test rates download endpoint"""
        success, response = self.run_test(
            "Rates CSV Download",
            "GET",
            "rates/download",
            200
        )
        if success and response:
            content_type = response.headers.get('content-type', '')
            if 'csv' in content_type.lower() or 'text' in content_type.lower():
                print(f"   📄 CSV download working, content-type: {content_type}")
            else:
                print(f"   ⚠️  Unexpected content-type: {content_type}")
        return success

    def test_contact_form(self):
        """Test contact form submission"""
        test_data = {
            "name": f"Test User {datetime.now().strftime('%H%M%S')}",
            "email": "test@example.com",
            "company": "Test Company",
            "phone": "+1234567890",
            "message": "This is a test message from API testing"
        }
        
        success, response = self.run_test(
            "Contact Form Submission",
            "POST",
            "contact",
            200,
            data=test_data
        )
        if success:
            try:
                data = response.json()
                if 'id' in data:
                    print(f"   📧 Contact created with ID: {data['id'][:8]}...")
                else:
                    print("   ⚠️  No ID returned in contact response")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_referral_form(self):
        """Test referral form submission"""
        test_data = {
            "referrer_name": f"Referrer {datetime.now().strftime('%H%M%S')}",
            "referrer_email": "referrer@example.com",
            "referrer_company": "Referrer Company",
            "referee_name": f"Referee {datetime.now().strftime('%H%M%S')}",
            "referee_email": "referee@example.com",
            "referee_company": "Referee Company",
            "referee_phone": "+1234567890",
            "notes": "Test referral submission"
        }
        
        success, response = self.run_test(
            "Referral Form Submission",
            "POST",
            "referral",
            200,
            data=test_data
        )
        if success:
            try:
                data = response.json()
                if 'id' in data:
                    print(f"   🤝 Referral created with ID: {data['id'][:8]}...")
                else:
                    print("   ⚠️  No ID returned in referral response")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_login_valid(self):
        """Test login with valid credentials"""
        test_data = {
            "username": "hemantpc",
            "password": "112233"
        }
        
        success, response = self.run_test(
            "Portal Login (Valid)",
            "POST",
            "auth/login",
            200,
            data=test_data
        )
        
        if success:
            try:
                data = response.json()
                if data.get('success') and 'token' in data and 'user' in data:
                    print(f"   ✅ Login successful for user: {data['user'].get('username')}")
                    print(f"   💰 User balance: ${data['user'].get('credit', 0)}")
                    # Store token for authenticated requests
                    self.auth_token = data['token']
                    self.user_id = data['user'].get('id')
                    return True
                else:
                    print("   ⚠️  Login response missing required fields")
                    return False
            except:
                print("   ⚠️  Invalid JSON response")
                return False
        return False

    def test_login_invalid(self):
        """Test login with invalid credentials"""
        test_data = {
            "username": "invalid",
            "password": "wrong"
        }
        
        success, response = self.run_test(
            "Portal Login (Invalid)",
            "POST",
            "auth/login",
            401,
            data=test_data
        )
        
        if success:
            print("   ✅ Login properly rejected invalid credentials")
            return True
        return False

    def test_plans(self):
        """Test plans endpoint"""
        success, response = self.run_test(
            "Plans Endpoint",
            "GET",
            "plans",
            200
        )
        if success:
            try:
                data = response.json()
                plans = data.get('plans', [])
                if plans:
                    print(f"   📋 Found {len(plans)} plans: {', '.join([p.get('name', 'Unknown') for p in plans])}")
                    # Check for required plan structure
                    required_fields = ['id', 'name', 'routes', 'description']
                    for plan in plans:
                        missing = [f for f in required_fields if f not in plan]
                        if missing:
                            print(f"   ⚠️  Plan {plan.get('name')} missing fields: {missing}")
                else:
                    print("   ⚠️  No plans found")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_currencies(self):
        """Test currencies endpoint"""
        success, response = self.run_test(
            "Currencies Endpoint",
            "GET",
            "currencies",
            200
        )
        if success:
            try:
                data = response.json()
                currencies = data.get('currencies', [])
                if currencies:
                    currency_codes = [c.get('code') for c in currencies]
                    print(f"   💱 Found currencies: {', '.join(currency_codes)}")
                    # Check for expected currencies
                    expected = ['USD', 'EUR', 'GBP', 'INR']
                    missing = [c for c in expected if c not in currency_codes]
                    if missing:
                        print(f"   ⚠️  Missing expected currencies: {missing}")
                else:
                    print("   ⚠️  No currencies found")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_with_currency(self):
        """Test rates with different currency"""
        success, response = self.run_test(
            "Rates with EUR Currency",
            "GET",
            "rates",
            200,
            params={'currency': 'EUR', 'page_size': 5}
        )
        if success:
            try:
                data = response.json()
                currency = data.get('currency')
                rates_data = data.get('data', [])
                print(f"   💶 Currency conversion working: {currency}")
                if rates_data and rates_data[0].get('currency') == 'EUR':
                    print("   ✅ Rates correctly converted to EUR")
                else:
                    print("   ⚠️  Currency conversion not applied to rate data")
            except:
                print("   ⚠️  Invalid JSON response")
        return success

    def test_rates_with_plan(self):
        """Test rates with different plans"""
        plans = ['silver', 'gold', 'platinum']
        all_success = True
        
        for plan in plans:
            success, response = self.run_test(
                f"Rates for {plan.title()} Plan",
                "GET",
                "rates",
                200,
                params={'plan': plan, 'page_size': 5}
            )
            if success:
                try:
                    data = response.json()
                    plan_name = data.get('plan')
                    rates_count = len(data.get('data', []))
                    print(f"   📊 {plan.title()} plan: {rates_count} rates returned")
                    if plan_name != plan:
                        print(f"   ⚠️  Expected plan '{plan}', got '{plan_name}'")
                except:
                    print("   ⚠️  Invalid JSON response")
            else:
                all_success = False
        
        return all_success

    def test_authenticated_endpoints(self):
        """Test authenticated user endpoints"""
        if not self.auth_token:
            print("   ⚠️  No auth token available, skipping authenticated tests")
            return False

        # Test user balance
        success1, response = self.run_test(
            "User Balance",
            "GET",
            "user/balance",
            200,
            auth_required=True
        )
        
        if success1:
            try:
                data = response.json()
                if data.get('success'):
                    credit = data.get('credit', 0)
                    print(f"   💰 Current balance: ${credit}")
                else:
                    print("   ⚠️  Balance request unsuccessful")
            except:
                print("   ⚠️  Invalid JSON response")

        # Test SIP accounts
        success2, response = self.run_test(
            "User SIP Accounts",
            "GET",
            "user/sip",
            200,
            auth_required=True
        )
        
        if success2:
            try:
                data = response.json()
                if data.get('success'):
                    accounts = data.get('accounts', [])
                    total = data.get('total', 0)
                    print(f"   📞 SIP Accounts: {total} total, {len(accounts)} returned")
                else:
                    print("   ⚠️  SIP accounts request unsuccessful")
            except:
                print("   ⚠️  Invalid JSON response")

        # Test CDR
        success3, response = self.run_test(
            "User CDR",
            "GET",
            "user/cdr",
            200,
            params={'limit': 5},
            auth_required=True
        )
        
        if success3:
            try:
                data = response.json()
                if data.get('success'):
                    cdrs = data.get('cdrs', [])
                    total = data.get('total', 0)
                    print(f"   📋 CDR Records: {total} total, {len(cdrs)} returned")
                else:
                    print("   ⚠️  CDR request unsuccessful")
            except:
                print("   ⚠️  Invalid JSON response")

        # Test WebRTC config
        success4, response = self.run_test(
            "WebRTC Config",
            "GET",
            "user/webrtc-config",
            200,
            auth_required=True
        )
        
        if success4:
            try:
                data = response.json()
                if 'sip_domain' in data and 'wss_server' in data:
                    print(f"   🌐 WebRTC Config: {data.get('sip_domain')}")
                else:
                    print("   ⚠️  WebRTC config missing required fields")
            except:
                print("   ⚠️  Invalid JSON response")

        # Test payment history
        success5, response = self.run_test(
            "Payment History",
            "GET",
            "payment/history",
            200,
            auth_required=True
        )
        
        if success5:
            try:
                data = response.json()
                payments = data.get('payments', [])
                print(f"   💳 Payment History: {len(payments)} records")
            except:
                print("   ⚠️  Invalid JSON response")

        return all([success1, success2, success3, success4, success5])

def main():
    print("🚀 Starting CyberX Calls API Testing")
    print("=" * 50)
    
    # Setup
    tester = CyberXAPITester()
    
    # Run all tests in order
    test_methods = [
        tester.test_api_root,
        tester.test_stats,
        tester.test_countries,
        tester.test_currencies,
        tester.test_plans,
        tester.test_rates_basic,
        tester.test_rates_search,
        tester.test_rates_with_currency,
        tester.test_rates_with_plan,
        tester.test_rates_download,
        tester.test_contact_form,
        tester.test_referral_form,
        tester.test_login_invalid,
        tester.test_login_valid,  # This sets the auth token
        tester.test_authenticated_endpoints
    ]
    
    for test_method in test_methods:
        try:
            test_method()
        except Exception as e:
            print(f"❌ Test {test_method.__name__} failed with exception: {e}")
            tester.results.append({
                "test": test_method.__name__,
                "status": "FAIL",
                "error": f"Exception: {str(e)}"
            })
    
    # Print results
    print("\n" + "=" * 50)
    print(f"📊 Test Results: {tester.tests_passed}/{tester.tests_run} tests passed")
    
    # Print detailed results
    failed_tests = [r for r in tester.results if r['status'] == 'FAIL']
    if failed_tests:
        print(f"\n❌ {len(failed_tests)} Failed Tests:")
        for test in failed_tests:
            print(f"   • {test['test']}: {test.get('error', 'Unknown error')}")
    
    success_rate = (tester.tests_passed / tester.tests_run * 100) if tester.tests_run > 0 else 0
    print(f"\n🎯 Success Rate: {success_rate:.1f}%")
    
    return 0 if tester.tests_passed == tester.tests_run else 1

if __name__ == "__main__":
    sys.exit(main())