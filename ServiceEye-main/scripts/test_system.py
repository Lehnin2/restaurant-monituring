"""
Comprehensive system test
"""
import requests
import time
import sys

API_URL = 'http://localhost:8086'

def test_api_health():
    """Test API health"""
    print("Testing API health...")
    try:
        response = requests.get(f'{API_URL}/health')
        if response.status_code == 200:
            print("✅ API is healthy")
            return True
        else:
            print(f"❌ API returned status {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ API connection failed: {e}")
        return False


def test_tables():
    """Test tables endpoint"""
    print("\nTesting tables endpoint...")
    try:
        response = requests.get(f'{API_URL}/tables')
        if response.status_code == 200:
            tables = response.json()
            print(f"✅ Found {len(tables)} tables")
            for table in tables:
                print(f"   Table {table['table_number']}: capacity={table['capacity']}, zone={table['zone']}")
            return True
        else:
            print(f"❌ Failed to get tables: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_analytics():
    """Test analytics endpoint"""
    print("\nTesting analytics endpoint...")
    try:
        response = requests.get(f'{API_URL}/analytics/current')
        if response.status_code == 200:
            analytics = response.json()
            print("✅ Analytics retrieved:")
            print(f"   Occupancy rate: {analytics.get('occupancy_rate', 0)*100:.1f}%")
            print(f"   Occupied tables: {analytics.get('occupied_tables', 0)}/{analytics.get('total_tables', 0)}")
            print(f"   Avg wait time: {analytics.get('avg_wait_time', 0):.1f}s")
            print(f"   Total customers: {analytics.get('total_customers', 0)}")
            return True
        elif response.status_code == 404:
            print("⚠️  No analytics data yet (system needs to run first)")
            return True
        else:
            print(f"❌ Failed to get analytics: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_active_sessions():
    """Test active sessions endpoint"""
    print("\nTesting active sessions...")
    try:
        response = requests.get(f'{API_URL}/sessions/active')
        if response.status_code == 200:
            sessions = response.json()
            print(f"✅ Found {len(sessions)} active sessions")
            for session in sessions:
                print(f"   Table {session['table_id']}: {session['num_customers']} customers")
            return True
        else:
            print(f"❌ Failed to get sessions: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_analytics_summary():
    """Test analytics summary"""
    print("\nTesting analytics summary...")
    try:
        response = requests.get(f'{API_URL}/analytics/summary?hours=24')
        if response.status_code == 200:
            summary = response.json()
            print("✅ Analytics summary retrieved:")
            print(f"   Data points: {summary.get('data_points', 0)}")
            if summary.get('data_points', 0) > 0:
                print(f"   Avg occupancy: {summary.get('avg_occupancy_rate', 0):.1f}%")
                print(f"   Peak occupancy: {summary.get('peak_occupancy', 0):.1f}%")
            return True
        else:
            print(f"❌ Failed to get summary: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def test_dashboard():
    """Test dashboard access"""
    print("\nTesting dashboard...")
    try:
        response = requests.get(f'{API_URL}/dashboard/index.html')
        if response.status_code == 200:
            print("✅ Dashboard is accessible")
            print(f"   URL: {API_URL}/dashboard/index.html")
            return True
        else:
            print(f"❌ Dashboard not accessible: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False


def main():
    print("=" * 60)
    print("SMART SERVICE SYSTEM TEST")
    print("=" * 60)
    
    tests = [
        test_api_health,
        test_tables,
        test_analytics,
        test_active_sessions,
        test_analytics_summary,
        test_dashboard
    ]
    
    passed = 0
    failed = 0
    
    for test in tests:
        if test():
            passed += 1
        else:
            failed += 1
        time.sleep(0.5)
    
    print("\n" + "=" * 60)
    print(f"RESULTS: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed == 0:
        print("\n✅ All tests passed! System is ready.")
        print(f"\n📊 Dashboard: {API_URL}/dashboard/index.html")
        print(f"📖 API Docs: {API_URL}/docs")
    else:
        print("\n⚠️  Some tests failed. Check the errors above.")
        sys.exit(1)


if __name__ == "__main__":
    main()
