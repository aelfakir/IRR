import streamlit as st
from twilio.rest import Client
from twilio.base.exceptions import TwilioRestException
import numpy_financial as npf

# --- TWILIO SETUP ---
# Get these from your Twilio Console (Verify Service is a separate section)
TWILIO_ACCOUNT_SID = st.secrets["TWILIO_ACCOUNT_SID"]
TWILIO_AUTH_TOKEN = st.secrets["TWILIO_AUTH_TOKEN"]
VERIFY_SERVICE_SID = st.secrets["VERIFY_SERVICE_SID"]

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)

# --- APP STATE MANAGEMENT ---
if "auth_state" not in st.session_state:
    st.session_state.auth_state = "input_phone" # Options: input_phone, verify_code, authenticated
if "user_phone" not in st.session_state:
    st.session_state.user_phone = ""

st.title("🔐 Secure IRR Calculator")

# --- STEP 1: ASK FOR PHONE NUMBER ---
if st.session_state.auth_state == "input_phone":
    phone_number = st.text_input("Enter your phone number (with country code, e.g., +1234567890)")
    if st.button("Send Verification Code"):
        try:
            # Twilio Verify handles code generation and sending
            client.verify.v2.services(VERIFY_SERVICE_SID) \
                .verifications \
                .create(to=phone_number, channel='sms')
            
            st.session_state.user_phone = phone_number
            st.session_state.auth_state = "verify_code"
            st.rerun()
        except Exception as e:
            st.error(f"Error sending code: {e}")

# --- STEP 2: VERIFY THE CODE ---
elif st.session_state.auth_state == "verify_code":
    st.info(f"A code was sent to {st.session_state.user_phone}")
    otp_code = st.text_input("Enter the 6-digit code from your SMS", type="password")
    
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Verify Code"):
            try:
                check = client.verify.v2.services(VERIFY_SERVICE_SID) \
                    .verification_checks \
                    .create(to=st.session_state.user_phone, code=otp_code)
                
                if check.status == "approved":
                    st.session_state.auth_state = "authenticated"
                    st.rerun()
                else:
                    st.error("Invalid code. Please try again.")
            except TwilioRestException:
                st.error("Expired or incorrect code.")
    with col2:
        if st.button("Restart"):
            st.session_state.auth_state = "input_phone"
            st.rerun()

# --- STEP 3: THE ACTUAL CALCULATOR ---
elif st.session_state.auth_state == "authenticated":
    st.success(f"Verified as {st.session_state.user_phone}")
    
    if st.button("Log Out"):
        st.session_state.auth_state = "input_phone"
        st.rerun()

    st.divider()
    st.header("IRR Calculation")
    init_inv = st.number_input("Initial Investment (Negative)", value=-1000)
    c_flows = st.text_input("Future Cash Flows (comma separated)", "400, 400, 400, 400")
    
    if st.button("Calculate"):
        flows = [init_inv] + [float(x.strip()) for x in c_flows.split(",")]
        irr_val = npf.irr(flows)
        st.metric("Internal Rate of Return", f"{irr_val:.2%}")