/**
 * api.js - Handles all communication between the Frontend (View) and Flask Backend.
 *
 * All calendar rules, holiday deduplication, break detection, and ML predictions
 * happen on the Flask backend. Mock data below is kept strictly separate and is
 * ONLY used as a temporary fallback if the backend server is offline.
 */

const API_BASE_URL = "http://127.0.0.1:5000/api";

// ============================================================================
// TEMPORARY MOCK DATA (used only when Flask backend is unreachable)
// ============================================================================
const MOCK_FESTIVALS = [
  {
    festival_name: "Makara Sankranti Festival",
    date: "2027-01-15",
    year: 2027,
    state: "Karnataka",
    holiday_type: "general",
    source: "Mock Sample (Offline Fallback)",
    verification_status: "verified",
    notes: "Sample fallback entry",
  },
  {
    festival_name: "Republic Day",
    date: "2027-01-26",
    year: 2027,
    state: "Karnataka",
    holiday_type: "general",
    source: "Mock Sample (Offline Fallback)",
    verification_status: "verified",
    notes: "Sample fallback entry",
  },
  {
    festival_name: "Good Friday",
    date: "2027-03-26",
    year: 2027,
    state: "Karnataka",
    holiday_type: "general",
    source: "Mock Sample (Offline Fallback)",
    verification_status: "verified",
    notes: "Sample fallback entry",
  },
  {
    festival_name: "Deepavali",
    date: "2027-10-30",
    year: 2027,
    state: "Karnataka",
    holiday_type: "general",
    source: "Mock Sample (Offline Fallback)",
    verification_status: "verified",
    notes: "Sample fallback entry",
  },
  {
    festival_name: "Kannada Rajyotsava",
    date: "2027-11-01",
    year: 2027,
    state: "Karnataka",
    holiday_type: "general",
    source: "Mock Sample (Offline Fallback)",
    verification_status: "verified",
    notes: "Sample fallback entry",
  },
];

const MOCK_PLAN_RESPONSE = {
  _isMockFallback: true,
  request_summary: {
    year: 2027,
    state: "Karnataka",
    weekly_holidays: ["Sunday"],
    saturday_rule: "even",
    custom_saturdays: [],
    max_leave_days: 2,
    min_break_days: 3,
    available_leave_balance: 10,
  },
  statistics: {
    year: 2027,
    total_days: 365,
    working_days: 271,
    total_holidays: 94,
    weekly_off_days: 76,
    festival_holiday_days: 24,
    overlapping_holiday_days: 6,
    net_extra_festival_days: 18,
    restricted_holiday_days: 20,
  },
  recommendation_summary: {
    total_opportunities: 3,
    natural_long_weekends: 2,
    tier_counts: {
      "Highly Recommended": 2,
      "Moderately Recommended": 1,
      "Less Recommended": 0,
    },
  },
  natural_breaks: [
    {
      start_date: "2027-03-26",
      end_date: "2027-03-28",
      total_days: 3,
      leave_days_required: 0,
      leave_dates: [],
      festival_names: ["Good Friday"],
      break_category: "3-day",
    },
  ],
  recommendations: [
    {
      opportunity_id: "2027-10-28_2027-11-01",
      rank: 1,
      start_date: "2027-10-28",
      end_date: "2027-11-01",
      total_days: 5,
      leave_days_required: 1,
      leave_dates: ["2027-10-29"],
      holiday_dates: ["2027-10-28", "2027-10-30", "2027-10-31", "2027-11-01"],
      festival_names: ["Naraka Chaturdashi", "Deepavali", "Kannada Rajyotsava"],
      has_festival: true,
      start_day_of_week: "Thursday",
      month_name: "October",
      break_category: "5+ day",
      efficiency_score: 2.5,
      ml_recommendation: "Highly Recommended",
      ml_confidence: 0.932,
    },
    {
      opportunity_id: "2027-03-26_2027-03-28",
      rank: 2,
      start_date: "2027-03-26",
      end_date: "2027-03-28",
      total_days: 3,
      leave_days_required: 0,
      leave_dates: [],
      holiday_dates: ["2027-03-26", "2027-03-27", "2027-03-28"],
      festival_names: ["Good Friday"],
      has_festival: true,
      start_day_of_week: "Friday",
      month_name: "March",
      break_category: "3-day",
      efficiency_score: 3.0,
      ml_recommendation: "Highly Recommended",
      ml_confidence: 0.617,
    },
    {
      opportunity_id: "2027-01-23_2027-01-26",
      rank: 3,
      start_date: "2027-01-23",
      end_date: "2027-01-26",
      total_days: 4,
      leave_days_required: 1,
      leave_dates: ["2027-01-25"],
      holiday_dates: ["2027-01-23", "2027-01-24", "2027-01-26"],
      festival_names: ["Republic Day"],
      has_festival: true,
      start_day_of_week: "Saturday",
      month_name: "January",
      break_category: "4-day",
      efficiency_score: 2.0,
      ml_recommendation: "Moderately Recommended",
      ml_confidence: 0.55,
    },
  ],
  festivals: MOCK_FESTIVALS,
  calendar: [],
};

// ============================================================================
// REAL FLASK API CALLS
// ============================================================================
async function apiFetch(endpoint, options = {}) {
  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });

  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.error || `Request failed with status ${response.status}`);
  }
  return data;
}

const HolidayAPI = {
  /** Check if the Flask server is running. */
  async checkHealth() {
    try {
      const data = await apiFetch("/health");
      return { online: true, data };
    } catch (error) {
      return { online: false, error: error.message };
    }
  },

  /** Submit user settings to POST /api/plan (falls back to mock only if offline). */
  async generatePlan(payload) {
    try {
      const data = await apiFetch("/plan", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      data._isMockFallback = false;
      return data;
    } catch (error) {
      // Only fall back to mock sample on network connection failure, not validation 400s.
      if (error instanceof TypeError) {
        console.warn("Backend offline, using temporary mock data:", error.message);
        return structuredClone(MOCK_PLAN_RESPONSE);
      }
      throw error;
    }
  },

  /** Fetch festivals from GET /api/festivals. */
  async getFestivals(year = "", state = "") {
    const params = new URLSearchParams();
    if (year) params.set("year", year);
    if (state) params.set("state", state);
    const query = params.toString() ? `?${params.toString()}` : "";

    try {
      const data = await apiFetch(`/festivals${query}`);
      data._isMockFallback = false;
      return data;
    } catch (error) {
      if (error instanceof TypeError) {
        return {
          _isMockFallback: true,
          states: ["Andhra Pradesh", "Karnataka", "Kerala", "Tamil Nadu"],
          count: MOCK_FESTIVALS.length,
          festivals: MOCK_FESTIVALS,
        };
      }
      throw error;
    }
  },

  /** Add or update a festival via POST /api/festivals. */
  async saveFestival(festivalPayload) {
    return apiFetch("/festivals", {
      method: "POST",
      body: JSON.stringify(festivalPayload),
    });
  },

  /** Fetch Random Forest evaluation metrics from GET /api/ml-info. */
  async getModelInfo() {
    return apiFetch("/ml-info");
  },
};
