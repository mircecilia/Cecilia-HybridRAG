import streamlit as st


def inject_global_theme() -> None:
    st.markdown(
        """
        <style>
        :root {
            --ink-900: #172033;
            --ink-700: #3f4f66;
            --ink-500: #4768b5;
            --sky-50: #f6f8fc;
            --sky-100: #eef3fa;
            --sky-200: #dce7f7;
            --line-soft: #d8e0ec;
            --paper: #ffffff;
            --success: #166534;
            --warn: #92400e;
            --badge-high-bg: #ecfdf3;
            --badge-high-line: #bbf7d0;
            --badge-mid-bg: #fff7ed;
            --badge-mid-line: #fed7aa;
            --badge-low-bg: #eff6ff;
            --badge-low-line: #bfdbfe;
            --workspace-grad-start: #ffffff;
            --workspace-grad-end: #f3f7fb;
            --workspace-title: #172033;
            --workspace-chip-bg: #ffffff;
            --workspace-chip-line: #cfe2ff;
            --workspace-hint-bg: #f5f9ff;
            --workspace-card-title: #172033;
            --workspace-card-sub: #526174;
            --trace-item-bg: #f8fbff;
            --trace-item-line: #dbeafe;
            --trace-meta-bg: #eef5ff;
            --trace-content: #163a66;
            --ctx-card-bg: #f8fbff;
            --ctx-card-line: #d9e8ff;
            --ctx-kpi-bg: #ffffff;
            --ctx-kpi-line: #dbeafe;
            --ctx-bar-bg: #e9f1ff;
            --ctx-bar-fill-start: #4768b5;
            --ctx-bar-fill-end: #14b8a6;
            --ctx-bar-free-start: #16a34a;
            --ctx-bar-free-end: #86efac;
            --ctx-cat-1: #2563eb;
            --ctx-cat-2: #0891b2;
            --ctx-cat-3: #7c3aed;
            --ctx-cat-4: #ea580c;
            --ctx-cat-5: #dc2626;
            --ctx-cat-6: #0d9488;
            --ctx-cat-7: #16a34a;
            --ctx-cat-8: #d97706;
        }
        @media (prefers-color-scheme: dark) {
            :root {
                --ink-900: #dbeafe;
                --ink-700: #bfdbfe;
                --ink-500: #93c5fd;
                --sky-50: #0b1425;
                --sky-100: #122038;
                --sky-200: #213654;
                --line-soft: #2b3f60;
                --paper: #0a1221;
                --success: #86efac;
                --warn: #fdba74;
                --badge-high-bg: #052e1a;
                --badge-high-line: #166534;
                --badge-mid-bg: #422006;
                --badge-mid-line: #92400e;
                --badge-low-bg: #0c2142;
                --badge-low-line: #1d4e89;
                --workspace-grad-start: #0f1a2d;
                --workspace-grad-end: #172640;
                --workspace-title: #dbeafe;
                --workspace-chip-bg: #0a1221;
                --workspace-chip-line: #365077;
                --workspace-hint-bg: #0f1d34;
                --workspace-card-title: #e2edff;
                --workspace-card-sub: #9fbee8;
                --trace-item-bg: #0f1d34;
                --trace-item-line: #2f476a;
                --trace-meta-bg: #1a2d49;
                --trace-content: #d2e6ff;
                --ctx-card-bg: #0f1d34;
                --ctx-card-line: #2f476a;
                --ctx-kpi-bg: #0a1221;
                --ctx-kpi-line: #2f476a;
                --ctx-bar-bg: #1c2f4c;
                --ctx-bar-fill-start: #60a5fa;
                --ctx-bar-fill-end: #93c5fd;
                --ctx-bar-free-start: #22c55e;
                --ctx-bar-free-end: #86efac;
                --ctx-cat-1: #60a5fa;
                --ctx-cat-2: #22d3ee;
                --ctx-cat-3: #a78bfa;
                --ctx-cat-4: #fb923c;
                --ctx-cat-5: #f87171;
                --ctx-cat-6: #2dd4bf;
                --ctx-cat-7: #86efac;
                --ctx-cat-8: #fbbf24;
            }
        }
        html, body, .stApp {
            color: var(--ink-900);
            font-family: Inter, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
            background:
                radial-gradient(circle at 8% 0%, rgba(71, 104, 181, 0.13), transparent 30%),
                radial-gradient(circle at 92% 6%, rgba(20, 184, 166, 0.12), transparent 28%),
                linear-gradient(180deg, #f7f9fc 0%, #eef3f8 100%);
        }
        header[data-testid="stHeader"] {
            background: transparent !important;
        }
        div[data-testid="stDecoration"],
        footer {
            display: none !important;
        }
        .block-container {
            max-width: 1180px;
            padding-top: 1.4rem !important;
            padding-bottom: 2.5rem !important;
        }
        h1, h2, h3 {
            color: var(--ink-900);
            letter-spacing: 0;
        }
        h1 {
            font-size: clamp(2rem, 4vw, 3rem);
            line-height: 1.08;
            font-weight: 780;
            margin-bottom: 0.25rem;
        }
        h2 {
            font-size: 1.45rem;
            line-height: 1.25;
            font-weight: 720;
        }
        h3 {
            font-size: 1.06rem;
            line-height: 1.35;
            font-weight: 700;
        }
        p, li, label, [data-testid="stMarkdownContainer"] {
            line-height: 1.65;
        }
        [data-testid="stSidebar"] {
            background: rgba(244, 248, 252, 0.94);
            border-right: 1px solid var(--line-soft);
            box-shadow: 10px 0 30px rgba(23, 32, 51, 0.05);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
            color: var(--ink-900);
        }
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
        [data-testid="stCaptionContainer"] {
            color: var(--ink-700);
        }
        [data-testid="stSidebarNav"] a {
            min-height: 42px;
            border-radius: 8px;
            margin: 2px 8px;
            color: var(--ink-700);
        }
        [data-testid="stSidebarNav"] a:hover {
            background: rgba(71, 104, 181, 0.08);
            color: var(--ink-900);
        }
        [data-testid="stSidebarNav"] a[aria-current="page"] {
            background: #ffffff;
            color: var(--ink-900);
            box-shadow: 0 8px 20px rgba(23, 32, 51, 0.08);
        }
        [data-testid="stVerticalBlockBorderWrapper"],
        [data-testid="stExpander"] {
            border-color: var(--line-soft) !important;
            border-radius: 8px !important;
            background: rgba(255, 255, 255, 0.86) !important;
            box-shadow: 0 12px 28px rgba(23, 32, 51, 0.06);
        }
        [data-testid="stExpander"] details {
            border-radius: 8px !important;
        }
        [data-testid="stExpander"] summary {
            min-height: 44px;
            color: var(--ink-900);
            font-weight: 650;
        }
        .stButton > button,
        div[data-testid="stChatInput"] button,
        [data-testid="stFormSubmitButton"] button {
            min-height: 44px;
            border-radius: 8px !important;
            border: 1px solid #b9c8df !important;
            background: #ffffff !important;
            color: var(--ink-900) !important;
            font-weight: 650 !important;
            box-shadow: 0 6px 14px rgba(23, 32, 51, 0.06);
            transition: transform 160ms ease, box-shadow 160ms ease, border-color 160ms ease, background 160ms ease;
        }
        .stButton > button:hover,
        div[data-testid="stChatInput"] button:hover,
        [data-testid="stFormSubmitButton"] button:hover {
            border-color: #4768b5 !important;
            box-shadow: 0 10px 22px rgba(23, 32, 51, 0.1);
            transform: translateY(-1px);
        }
        .stButton > button[kind="primary"],
        .stButton > button[data-testid="baseButton-primary"],
        div[data-testid="stChatInput"] button {
            background: linear-gradient(135deg, #eaf2ff 0%, #e5fbf7 100%) !important;
            border-color: #aebfdb !important;
            color: #24364f !important;
            box-shadow: 0 8px 18px rgba(71, 104, 181, 0.12);
        }
        .stButton > button[kind="primary"]:hover,
        .stButton > button[data-testid="baseButton-primary"]:hover,
        div[data-testid="stChatInput"] button:hover {
            background: linear-gradient(135deg, #dfeaff 0%, #d8f7f1 100%) !important;
            border-color: #8fa6cc !important;
            color: #172033 !important;
        }
        .stButton > button:disabled,
        div[data-testid="stChatInput"] button:disabled {
            opacity: 0.52;
            transform: none;
            box-shadow: none;
        }
        div[data-baseweb="input"] input,
        div[data-baseweb="textarea"] textarea,
        div[data-testid="stTextInput"] input,
        div[data-testid="stTextArea"] textarea {
            min-height: 44px;
            border-radius: 8px !important;
            border-color: #cbd6e6 !important;
            background: #ffffff !important;
            color: var(--ink-900) !important;
        }
        div[data-baseweb="input"]:focus-within,
        div[data-baseweb="textarea"]:focus-within {
            box-shadow: 0 0 0 3px rgba(71, 104, 181, 0.16) !important;
            border-radius: 8px !important;
        }
        [data-testid="stSelectbox"],
        [data-testid="stMultiSelect"] {
            color: var(--ink-900);
        }
        div[data-testid="stChatMessage"] {
            max-width: 880px;
            margin-left: auto;
            margin-right: auto;
            border: 0 !important;
            background: transparent !important;
        }
        div[data-testid="stChatMessage"] div[data-testid="stChatMessageContent"] {
            border-radius: 8px !important;
            border: 1px solid var(--line-soft) !important;
            box-shadow: 0 12px 28px rgba(23, 32, 51, 0.06) !important;
            padding: 0.95rem 1.05rem !important;
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarUser"]) div[data-testid="stChatMessageContent"] {
            background: #ffffff !important;
        }
        div[data-testid="stChatMessage"]:has(div[data-testid="stChatMessageAvatarAssistant"]) div[data-testid="stChatMessageContent"] {
            background: #f6f9fe !important;
        }
        div[data-testid="stChatInput"] {
            max-width: 900px;
            margin: 0 auto;
        }
        code, pre {
            border-radius: 8px !important;
        }
        [data-testid="stAlert"] {
            border-radius: 8px;
            border: 1px solid var(--line-soft);
        }
        [data-testid="stFileUploader"] section {
            border-radius: 8px !important;
            border: 1px dashed #9fb0c8 !important;
            background: rgba(255, 255, 255, 0.72) !important;
        }
        .llm-page-subtitle {
            color: var(--ink-700);
            font-size: 1rem;
            margin: -0.3rem 0 1rem 0;
        }
        .llm-section-card {
            box-shadow: 0 12px 28px rgba(23, 32, 51, 0.06);
        }
        @media (prefers-reduced-motion: reduce) {
            *, *::before, *::after {
                animation-duration: 0.01ms !important;
                animation-iteration-count: 1 !important;
                scroll-behavior: auto !important;
                transition-duration: 0.01ms !important;
            }
        }
        .llm-section-card {
            background: var(--paper);
            border: 1px solid var(--line-soft);
            border-radius: 14px;
            padding: 12px 14px;
            margin: 8px 0 12px 0;
        }
        .llm-section-card h3, .llm-section-card h4 {
            color: var(--ink-900);
            margin-top: 0;
        }
        .llm-muted {
            color: var(--ink-700);
            font-size: 13px;
        }
        .llm-chip-row {
            display: flex;
            gap: 8px;
            flex-wrap: wrap;
        }
        .llm-chip {
            background: var(--sky-50);
            border: 1px solid var(--sky-200);
            color: var(--ink-700);
            border-radius: 999px;
            padding: 3px 10px;
            font-size: 12px;
            line-height: 1.4;
        }
        .llm-chat-input-status {
            display: flex;
            align-items: center;
            gap: 8px;
            color: var(--ink-700);
            font-size: 13px;
            margin: 6px 0 10px 0;
        }
        .llm-spinner {
            width: 14px;
            height: 14px;
            border-radius: 999px;
            border: 2px solid var(--sky-200);
            border-top-color: var(--ink-500);
            animation: llm-spin 0.8s linear infinite;
            flex-shrink: 0;
        }
        @keyframes llm-spin {
            from { transform: rotate(0deg); }
            to { transform: rotate(360deg); }
        }
        [data-testid="stChatInputSubmitButton"] button[disabled] {
            position: relative;
            color: transparent !important;
        }
        [data-testid="stChatInputSubmitButton"] button[disabled]::after {
            content: "";
            position: absolute;
            top: 50%;
            left: 50%;
            width: 14px;
            height: 14px;
            margin-top: -7px;
            margin-left: -7px;
            border-radius: 999px;
            border: 2px solid var(--sky-200);
            border-top-color: var(--ink-500);
            animation: llm-spin 0.8s linear infinite;
        }
        .llm-badge-high {
            background: var(--badge-high-bg);
            border: 1px solid var(--badge-high-line);
            color: var(--success);
            border-radius: 999px;
            padding: 2px 8px;
            font-size: 11px;
            font-weight: 600;
        }
        .llm-badge-mid {
            background: var(--badge-mid-bg);
            border: 1px solid var(--badge-mid-line);
            color: var(--warn);
            border-radius: 999px;
            padding: 2px 8px;
            font-size: 11px;
            font-weight: 600;
        }
        .llm-badge-low {
            background: var(--badge-low-bg);
            border: 1px solid var(--badge-low-line);
            color: var(--ink-700);
            border-radius: 999px;
            padding: 2px 8px;
            font-size: 11px;
            font-weight: 600;
        }
        .llm-trace-scroll {
            max-height: min(48vh, 460px);
            overflow-y: auto;
            padding-right: 4px;
        }
        .llm-trace-item {
            background: var(--trace-item-bg);
            border: 1px solid var(--trace-item-line);
            border-radius: 10px;
            padding: 8px 10px;
            margin-bottom: 8px;
        }
        .llm-trace-item-head {
            background: var(--trace-meta-bg);
            border-radius: 999px;
            display: inline-block;
            font-size: 12px;
            padding: 2px 10px;
            margin-bottom: 6px;
            color: var(--ink-700);
        }
        .llm-trace-item-content {
            color: var(--trace-content);
            font-size: 13px;
            line-height: 1.45;
            white-space: pre-wrap;
            word-break: break-word;
        }
        .llm-context-card {
            background: var(--ctx-card-bg);
            border: 1px solid var(--ctx-card-line);
            border-radius: 12px;
            padding: 10px 12px;
            margin: 6px 0 10px 0;
        }
        .llm-context-head {
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 8px;
            margin-bottom: 8px;
        }
        .llm-context-title {
            color: var(--ink-900);
            font-weight: 700;
            font-size: 13px;
        }
        .llm-context-health {
            border-radius: 999px;
            padding: 2px 9px;
            font-size: 11px;
            border: 1px solid var(--ctx-kpi-line);
            color: var(--ink-700);
            background: var(--ctx-kpi-bg);
            font-weight: 600;
            white-space: nowrap;
        }
        .llm-context-health-warn {
            border-color: var(--badge-mid-line);
            color: var(--warn);
            background: var(--badge-mid-bg);
        }
        .llm-context-health-risk {
            border-color: #ef4444;
            color: #dc2626;
            background: #fee2e2;
        }
        .llm-context-kpi-row {
            display: grid;
            grid-template-columns: repeat(2, minmax(0, 1fr));
            gap: 8px;
        }
        .llm-context-kpi {
            background: var(--ctx-kpi-bg);
            border: 1px solid var(--ctx-kpi-line);
            border-radius: 10px;
            padding: 6px 8px;
        }
        .llm-context-kpi .k {
            color: var(--ink-700);
            font-size: 11px;
        }
        .llm-context-kpi .v {
            color: var(--ink-900);
            font-size: 13px;
            font-weight: 700;
            margin-top: 2px;
        }
        .llm-context-item {
            margin-bottom: 10px;
        }
        .llm-context-item-head {
            display: flex;
            justify-content: space-between;
            gap: 8px;
            font-size: 12px;
            color: var(--ink-700);
            margin-bottom: 4px;
        }
        .llm-context-item-head .name {
            color: var(--ink-900);
            font-weight: 600;
        }
        .llm-context-matrix {
            border-radius: 10px;
            background: var(--ctx-bar-bg);
            border: 1px solid var(--ctx-kpi-line);
            padding: 6px;
            display: grid;
            grid-template-columns: repeat(20, minmax(0, 1fr));
            gap: 2px;
            margin-bottom: 10px;
        }
        .llm-context-cell {
            aspect-ratio: 1 / 1;
            border-radius: 2px;
            background: transparent;
        }
        .llm-context-cell.empty {
            box-shadow: inset 0 0 0 1px var(--ctx-kpi-line);
        }
        .llm-context-legend-item {
            display: flex;
            align-items: center;
            justify-content: space-between;
            gap: 8px;
            margin-bottom: 6px;
            font-size: 12px;
            color: var(--ink-700);
        }
        .llm-context-legend-left {
            display: flex;
            align-items: center;
            gap: 6px;
            min-width: 0;
        }
        .llm-context-dot {
            width: 9px;
            height: 9px;
            border-radius: 999px;
            flex-shrink: 0;
        }
        .llm-context-legend-label {
            color: var(--ink-900);
            font-weight: 600;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }
        .llm-context-legend-value {
            white-space: nowrap;
        }
        @media (max-width: 768px) {
            .llm-section-card {
                padding: 10px 10px;
                border-radius: 10px;
            }
            .llm-chip {
                font-size: 11px;
                padding: 2px 8px;
            }
            .llm-trace-scroll {
                max-height: min(42vh, 360px);
            }
            .llm-trace-item-content {
                font-size: 12px;
            }
            .llm-context-kpi-row {
                grid-template-columns: 1fr;
            }
            .llm-context-matrix {
                grid-template-columns: repeat(15, minmax(0, 1fr));
            }
            .llm-context-legend-item {
                font-size: 11px;
            }
        }
        </style>
    """,
        unsafe_allow_html=True,
    )
