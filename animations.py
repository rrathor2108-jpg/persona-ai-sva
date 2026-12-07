def get_animations_css():
    return """
    <style>
    [data-testid="stSidebar"] [data-baseweb="input"] button,
    [data-testid="stSidebar"] button[aria-label*="password" i],
    [data-testid="stSidebar"] input[type="password"]::-ms-reveal,
    [data-testid="stSidebar"] input[type="password"]::-ms-clear {
        display: none !important;
        pointer-events: none !important;
    }
    @keyframes svaFadeSlideUp {
        0% { opacity: 0; transform: translateY(10px); }
        100% { opacity: 1; transform: translateY(0); }
    }
    @keyframes svaMetricGrow {
        0% { transform: scaleX(0); opacity: 0.4; }
        100% { transform: scaleX(1); opacity: 1; }
    }
    [data-testid="stVerticalBlock"] > div {
        animation: svaFadeSlideUp 0.38s cubic-bezier(0.22, 1, 0.36, 1) both;
    }
    .sva-pass {
        transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1), box-shadow 0.25s ease !important;
    }
    .sva-pass:hover {
        transform: translateY(-3px) !important;
        box-shadow: 0 24px 44px -14px rgba(15, 23, 42, 0.18), 0 6px 16px rgba(15, 23, 42, 0.06) !important;
    }
    .sva-bar-fill {
        animation: svaMetricGrow 0.9s cubic-bezier(0.16, 1, 0.3, 1) 0.18s both !important;
    }
    button[data-baseweb="tab"] {
        transition: color 0.2s ease, background-color 0.2s ease !important;
        border-radius: 8px 8px 0 0 !important;
    }
    .stButton > button {
        transition: transform 0.14s ease, box-shadow 0.2s ease, background-color 0.2s ease !important;
    }
    .stButton > button:hover {
        transform: translateY(-1px) !important;
    }
    .stButton > button:active {
        transform: scale(0.975) !important;
    }
    </style>
    """
