"""Small offline translation helper for the FoodBridge Streamlit interface.

Supported languages: English (en), Hindi (hi) and Marathi (mr). No paid API
or network call is used. English is the default, so tests and API messages
stay in English unless the user selects another language.

Usage in the UI:
    from utils.i18n import t
    st.button(t("Log in"))

Use `t("English text")`. A missing translation silently falls back to English.
"""

from __future__ import annotations

LANGUAGES: dict[str, str] = {
    "en": "English",
    "hi": "हिन्दी",
    "mr": "मराठी",
}

DEFAULT_LANGUAGE = "en"
STATE_KEY = "ui_language"
SELECTOR_KEY = "ui_language_selector"

# English text -> {"hi": ..., "mr": ...}
TRANSLATIONS: dict[str, dict[str, str]] = {
    "Language": {"hi": "भाषा", "mr": "भाषा"},
    "Log out": {"hi": "लॉग आउट", "mr": "लॉग आउट"},
    "Yes": {"hi": "हाँ", "mr": "होय"},
    "No": {"hi": "नहीं", "mr": "नाही"},
    "All": {"hi": "सभी", "mr": "सर्व"},
    "All categories": {"hi": "सभी श्रेणियाँ", "mr": "सर्व श्रेणी"},
    "All statuses": {"hi": "सभी स्थितियाँ", "mr": "सर्व स्थिती"},
    "All types": {"hi": "सभी प्रकार", "mr": "सर्व प्रकार"},
    "Read": {"hi": "पढ़ा गया", "mr": "वाचलेले"},
    "Unread": {"hi": "अपठित", "mr": "न वाचलेले"},
    "Status": {"hi": "स्थिति", "mr": "स्थिती"},
    "Type": {"hi": "प्रकार", "mr": "प्रकार"},
    "Received": {"hi": "प्राप्त समय", "mr": "प्राप्त वेळ"},
    "Donation": {"hi": "दान", "mr": "देणगी"},
    "Allocation": {"hi": "आवंटन", "mr": "वाटप"},
    "Quantity": {"hi": "मात्रा", "mr": "प्रमाण"},
    "Portions": {"hi": "भाग", "mr": "भाग"},
    "City": {"hi": "शहर", "mr": "शहर"},
    "State": {"hi": "राज्य", "mr": "राज्य"},
    "Pincode": {"hi": "पिनकोड", "mr": "पिनकोड"},
    "Address": {"hi": "पता", "mr": "पत्ता"},
    "Email": {"hi": "ईमेल", "mr": "ईमेल"},
    "Phone": {"hi": "फ़ोन", "mr": "फोन"},
    "Full name": {"hi": "पूरा नाम", "mr": "पूर्ण नाव"},
    "Role": {"hi": "भूमिका", "mr": "भूमिका"},
    "Active": {"hi": "सक्रिय", "mr": "सक्रिय"},
    "Inactive": {"hi": "निष्क्रिय", "mr": "निष्क्रिय"},
    "Latitude": {"hi": "अक्षांश", "mr": "अक्षांश"},
    "Longitude": {"hi": "देशांतर", "mr": "रेखांश"},
    "Contact person": {"hi": "संपर्क व्यक्ति", "mr": "संपर्क व्यक्ती"},
    "Organization name": {"hi": "संगठन का नाम", "mr": "संस्थेचे नाव"},
    "City": {"hi": "शहर", "mr": "शहर"},
    "Service area": {"hi": "सेवा क्षेत्र", "mr": "सेवा क्षेत्र"},
    "Daily capacity": {"hi": "दैनिक क्षमता", "mr": "दैनिक क्षमता"},
    "Verified": {"hi": "सत्यापित", "mr": "पडताळणी झालेले"},
    "Pending": {"hi": "लंबित", "mr": "प्रलंबित"},
    "Rejected": {"hi": "अस्वीकृत", "mr": "नाकारलेले"},
    "Pickup address": {"hi": "पिकअप पता", "mr": "पिकअप पत्ता"},
    "Profile": {"hi": "प्रोफ़ाइल", "mr": "प्रोफाइल"},
    "Notifications": {"hi": "सूचनाएँ", "mr": "सूचना"},
    "Map": {"hi": "नक्शा", "mr": "नकाशा"},
    "Matching": {"hi": "मिलान", "mr": "जुळवणी"},
    "Donations": {"hi": "दान", "mr": "देणगी"},
    "Users": {"hi": "उपयोगकर्ता", "mr": "वापरकर्ते"},
    "Overview": {"hi": "अवलोकन", "mr": "आढावा"},
    "Dashboard": {"hi": "डैशबोर्ड", "mr": "डॅशबोर्ड"},
    "Dashboard / Home": {"hi": "डैशबोर्ड / होम", "mr": "डॅशबोर्ड / होम"},
    # Auth page
    "Log in": {"hi": "लॉग इन करें", "mr": "लॉग इन करा"},
    "Register as donor": {"hi": "दानदाता के रूप में पंजीकरण", "mr": "देणगीदार म्हणून नोंदणी"},
    "Register as NGO": {"hi": "NGO के रूप में पंजीकरण", "mr": "NGO म्हणून नोंदणी"},
    "AI-Powered Surplus Food Identification and Redistribution Platform": {
        "hi": "AI-संचालित अतिरिक्त भोजन पहचान और पुनर्वितरण मंच",
        "mr": "AI-आधारित अतिरिक्त अन्न ओळख आणि पुनर्वाटप मंच",
    },
    "Connecting food donors with NGOs to reduce food waste and support communities.": {
        "hi": "भोजन की बर्बादी कम करने और समुदायों की मदद के लिए भोजन दानदाताओं को NGOs से जोड़ना।",
        "mr": "अन्नाची वायफळ बर्बादी कमी करण्यासाठी आणि समुदायांना मदत करण्यासाठी देणगीदारांना NGO सोबत जोडणे.",
    },
    "Password": {"hi": "पासवर्ड", "mr": "पासवर्ड"},
    "Confirm password": {"hi": "पासवर्ड की पुष्टि करें", "mr": "पासवर्डची पुष्टी करा"},
    "Phone (optional)": {"hi": "फ़ोन (वैकल्पिक)", "mr": "फोन (ऐच्छिक)"},
    "Register as a food donor": {
        "hi": "भोजन दानदाता के रूप में पंजीकरण करें",
        "mr": "अन्न देणगीदार म्हणून नोंदणी करा",
    },
    "Restaurants, hotels, event organizers and others can list surplus food.": {
        "hi": "रेस्तरां, होटल, कार्यक्रम आयोजक और अन्य अतिरिक्त भोजन सूचीबद्ध कर सकते हैं।",
        "mr": "रेस्टॉरंट, हॉटेल, कार्यक्रम आयोजक आणि इतर अतिरिक्त अन्न सूचीबद्ध करू शकतात.",
    },
    "Account": {"hi": "खाता", "mr": "खाते"},
    "Organization and location": {"hi": "संगठन और स्थान", "mr": "संस्था आणि स्थान"},
    "Donor type": {"hi": "दानदाता प्रकार", "mr": "देणगीदार प्रकार"},
    "Contact person (optional)": {
        "hi": "संपर्क व्यक्ति (वैकल्पिक)",
        "mr": "संपर्क व्यक्ती (ऐच्छिक)",
    },
    "State (optional)": {"hi": "राज्य (वैकल्पिक)", "mr": "राज्य (ऐच्छिक)"},
    "Pincode (optional)": {"hi": "पिनकोड (वैकल्पिक)", "mr": "पिनकोड (ऐच्छिक)"},
    "Create donor account": {
        "hi": "दानदाता खाता बनाएँ",
        "mr": "देणगीदार खाते तयार करा",
    },
    "Register as an NGO": {
        "hi": "NGO के रूप में पंजीकरण करें",
        "mr": "NGO म्हणून नोंदणी करा",
    },
    "Submit your organization details for verification. An administrator reviews the request before your NGO becomes active for matching.": {
        "hi": "सत्यापन के लिए अपने संगठन का विवरण जमा करें। मिलान के लिए सक्रिय होने से पहले एक प्रशासक अनुरोध की समीक्षा करता है।",
        "mr": "पडताळणीसाठी तुमच्या संस्थेची माहिती सादर करा. जुळवणीसाठी सक्रिय होण्यापूर्वी प्रशासक विनंती तपासतो.",
    },
    "NGO name": {"hi": "NGO का नाम", "mr": "NGO चे नाव"},
    "Registration number": {"hi": "पंजीकरण संख्या", "mr": "नोंदणी क्रमांक"},
    "Organization address": {"hi": "संगठन का पता", "mr": "संस्थेचा पत्ता"},
    "Service area (km)": {"hi": "सेवा क्षेत्र (किमी)", "mr": "सेवा क्षेत्र (किमी)"},
    "Daily capacity (meal portions)": {
        "hi": "दैनिक क्षमता (भोजन भाग)",
        "mr": "दैनिक क्षमता (जेवणाचे भाग)",
    },
    "Verification details": {"hi": "सत्यापन विवरण", "mr": "पडताळणी तपशील"},
    "Submit NGO registration": {
        "hi": "NGO पंजीकरण जमा करें",
        "mr": "NGO नोंदणी सादर करा",
    },
    "Passwords do not match.": {
        "hi": "पासवर्ड मेल नहीं खाते।",
        "mr": "पासवर्ड जुळत नाहीत.",
    },
    "Registration failed. Please try again.": {
        "hi": "पंजीकरण विफल रहा। कृपया फिर से प्रयास करें।",
        "mr": "नोंदणी अयशस्वी. कृपया पुन्हा प्रयत्न करा.",
    },
    # Role and option labels
    "Food donor": {"hi": "भोजन दानदाता", "mr": "अन्न देणगीदार"},
    "Administrator": {"hi": "प्रशासक", "mr": "प्रशासक"},
    "Restaurant": {"hi": "रेस्तरां", "mr": "रेस्टॉरंट"},
    "Hotel": {"hi": "होटल", "mr": "हॉटेल"},
    "Event organizer": {"hi": "कार्यक्रम आयोजक", "mr": "कार्यक्रम आयोजक"},
    "Canteen": {"hi": "कैंटीन", "mr": "कँटीन"},
    "Bakery": {"hi": "बेकरी", "mr": "बेकरी"},
    "Grocery store": {"hi": "किराना दुकान", "mr": "किराणा दुकान"},
    "Household": {"hi": "घर", "mr": "घर"},
    "Other": {"hi": "अन्य", "mr": "इतर"},
    "Cooked meals": {"hi": "पके हुए भोजन", "mr": "शिजवलेले जेवण"},
    "Fruits and vegetables": {"hi": "फल और सब्जियाँ", "mr": "फळे आणि भाज्या"},
    "Dairy": {"hi": "डेयरी", "mr": "दुग्धजन्य"},
    "Packaged food": {"hi": "पैक किया भोजन", "mr": "पॅकबंद अन्न"},
    "Beverages": {"hi": "पेय", "mr": "पेये"},
    "Vegetarian": {"hi": "शाकाहारी", "mr": "शाकाहारी"},
    "Non-vegetarian": {"hi": "मांसाहारी", "mr": "मांसाहारी"},
    "Veg": {"hi": "शाकाहारी", "mr": "शाकाहारी"},
    "Non-Veg": {"hi": "मांसाहारी", "mr": "मांसाहारी"},
    "Kilograms (kg)": {"hi": "किलोग्राम (kg)", "mr": "किलोग्रॅम (kg)"},
    "Litres": {"hi": "लीटर", "mr": "लिटर"},
    "Packets": {"hi": "पैकेट", "mr": "पाकिटे"},
    "Boxes": {"hi": "बक्से", "mr": "बॉक्स"},
    "Available": {"hi": "उपलब्ध", "mr": "उपलब्ध"},
    "Partially allocated": {"hi": "आंशिक रूप से आवंटित", "mr": "अंशतः वाटप"},
    "Fully allocated": {"hi": "पूरी तरह आवंटित", "mr": "पूर्ण वाटप"},
    "Distributed": {"hi": "वितरित", "mr": "वाटप झाले"},
    "Expired": {"hi": "समय समाप्त", "mr": "मुदत संपली"},
    "Cancelled": {"hi": "रद्द", "mr": "रद्द"},
    "Info": {"hi": "जानकारी", "mr": "माहिती"},
    "Pickup": {"hi": "पिकअप", "mr": "पिकअप"},
    "Verification": {"hi": "सत्यापन", "mr": "पडताळणी"},
    "Expiry": {"hi": "समाप्ति", "mr": "मुदत"},
    "System": {"hi": "सिस्टम", "mr": "प्रणाली"},
    "Accepted": {"hi": "स्वीकृत", "mr": "स्वीकारले"},
    "Pickup scheduled": {"hi": "पिकअप निर्धारित", "mr": "पिकअप निश्चित"},
    "Collected": {"hi": "एकत्रित", "mr": "गोळा केले"},
    # Donor dashboard
    "Your donor account is active.": {
        "hi": "आपका दानदाता खाता सक्रिय है।",
        "mr": "तुमचे देणगीदार खाते सक्रिय आहे.",
    },
    "Create donation": {"hi": "दान बनाएँ", "mr": "देणगी तयार करा"},
    "My donations": {"hi": "मेरे दान", "mr": "माझ्या देणग्या"},
    "Recommended NGOs": {"hi": "अनुशंसित NGOs", "mr": "शिफारस केलेले NGO"},
    "New donation": {"hi": "नया दान", "mr": "नवीन देणगी"},
    "Food name": {"hi": "भोजन का नाम", "mr": "अन्नाचे नाव"},
    "Food category": {"hi": "भोजन श्रेणी", "mr": "अन्नाची श्रेणी"},
    "Food type": {"hi": "भोजन प्रकार", "mr": "अन्नाचा प्रकार"},
    "Unit": {"hi": "इकाई", "mr": "एकक"},
    "Estimated meal portions (optional)": {
        "hi": "अनुमानित भोजन भाग (वैकल्पिक)",
        "mr": "अंदाजित जेवणाचे भाग (ऐच्छिक)",
    },
    "Preparation date and time": {
        "hi": "तैयारी की तारीख और समय",
        "mr": "तयारीची तारीख आणि वेळ",
    },
    "Last consumption date and time": {
        "hi": "अंतिम उपभोग तारीख और समय",
        "mr": "शेवटच्या वापराची तारीख आणि वेळ",
    },
    "Food image (optional)": {"hi": "भोजन की छवि (वैकल्पिक)", "mr": "अन्नाचा फोटो (ऐच्छिक)"},
    "Description (optional)": {"hi": "विवरण (वैकल्पिक)", "mr": "वर्णन (ऐच्छिक)"},
    "Pickup details": {"hi": "पिकअप विवरण", "mr": "पिकअप तपशील"},
    "Contact name": {"hi": "संपर्क नाम", "mr": "संपर्काचे नाव"},
    "Pickup latitude": {"hi": "पिकअप अक्षांश", "mr": "पिकअप अक्षांश"},
    "Pickup longitude": {"hi": "पिकअप देशांतर", "mr": "पिकअप रेखांश"},
    "Contact phone (optional)": {
        "hi": "संपर्क फ़ोन (वैकल्पिक)",
        "mr": "संपर्क फोन (ऐच्छिक)",
    },
    "Storage and handling": {"hi": "भंडारण और संभाल", "mr": "साठवण आणि हाताळणी"},
    "Storage instructions": {"hi": "भंडारण निर्देश", "mr": "साठवण सूचना"},
    "Handling instructions (optional)": {
        "hi": "संभाल निर्देश (वैकल्पिक)",
        "mr": "हाताळणी सूचना (ऐच्छिक)",
    },
    "Post donation": {"hi": "दान पोस्ट करें", "mr": "देणगी पोस्ट करा"},
    "Filter by category": {"hi": "श्रेणी से फ़िल्टर करें", "mr": "श्रेणीनुसार गाळणी"},
    "Filter by status": {"hi": "स्थिति से फ़िल्टर करें", "mr": "स्थितीनुसार गाळणी"},
    "No donations match these filters yet.": {
        "hi": "अभी इन फ़िल्टर से कोई दान मेल नहीं खाता।",
        "mr": "या गाळणीशी जुळणारी कोणतीही देणगी नाही.",
    },
    "Select a donation to see its status history": {
        "hi": "स्थिति इतिहास देखने के लिए एक दान चुनें",
        "mr": "स्थिती इतिहास पाहण्यासाठी देणगी निवडा",
    },
    "Status history": {"hi": "स्थिति इतिहास", "mr": "स्थिती इतिहास"},
    "Best-matched NGOs": {"hi": "सर्वोत्तम मिलान वाले NGOs", "mr": "सर्वोत्तम जुळणारे NGO"},
    "Matching is a recommendation only. It does not create an allocation. NGOs still choose to accept donations under the normal rules.": {
        "hi": "मिलान केवल एक सुझाव है। यह आवंटन नहीं बनाता। NGOs सामान्य नियमों के तहत दान स्वीकार करना चुनते हैं।",
        "mr": "जुळवणी ही फक्त शिफारस आहे. ती वाटप तयार करत नाही. NGO नेहमीच्या नियमांनुसार देणगी स्वीकारतात.",
    },
    "Select your donation": {"hi": "अपना दान चुनें", "mr": "तुमची देणगी निवडा"},
    "Find matching NGOs": {"hi": "मिलान वाले NGOs खोजें", "mr": "जुळणारे NGO शोधा"},
    "No eligible NGOs match this donation right now.": {
        "hi": "अभी इस दान से कोई योग्य NGO मेल नहीं खाता।",
        "mr": "सध्या या देणगीशी कोणतेही पात्र NGO जुळत नाही.",
    },
    "NGO name": {"hi": "NGO का नाम", "mr": "NGO चे नाव"},
    "Location": {"hi": "स्थान", "mr": "स्थान"},
    "Distance": {"hi": "दूरी", "mr": "अंतर"},
    "Estimated travel time": {"hi": "अनुमानित यात्रा समय", "mr": "अंदाजित प्रवास वेळ"},
    "NGO open capacity": {"hi": "NGO की खुली क्षमता", "mr": "NGO ची मोकळी क्षमता"},
    "Portions needed for this donation": {
        "hi": "इस दान के लिए आवश्यक भाग",
        "mr": "या देणगीसाठी आवश्यक भाग",
    },
    "Match score": {"hi": "मिलान स्कोर", "mr": "जुळवणी गुण"},
    "Distance score": {"hi": "दूरी स्कोर", "mr": "अंतर गुण"},
    "Urgency score": {"hi": "तात्कालिकता स्कोर", "mr": "तातडी गुण"},
    "Capacity score": {"hi": "क्षमता स्कोर", "mr": "क्षमता गुण"},
    "Why this NGO is recommended": {
        "hi": "यह NGO क्यों अनुशंसित है",
        "mr": "हे NGO का शिफारस केले आहे",
    },
    "Only notifications addressed to your own account are shown.": {
        "hi": "केवल आपके खाते को भेजी गई सूचनाएँ दिखाई जाती हैं।",
        "mr": "फक्त तुमच्या खात्याला पाठवलेल्या सूचना दिसतात.",
    },
    "Unread notifications": {"hi": "अपठित सूचनाएँ", "mr": "न वाचलेल्या सूचना"},
    "Refresh notifications": {"hi": "सूचनाएँ रीफ़्रेश करें", "mr": "सूचना रिफ्रेश करा"},
    "Mark all as read": {"hi": "सभी को पढ़ा हुआ चिह्नित करें", "mr": "सर्व वाचलेले म्हणून चिन्हांकित करा"},
    "Mark as read": {"hi": "पढ़ा हुआ चिह्नित करें", "mr": "वाचलेले म्हणून चिन्हांकित करा"},
    "You have no notifications yet.": {
        "hi": "आपके पास अभी कोई सूचना नहीं है।",
        "mr": "तुमच्याकडे अजून कोणतीही सूचना नाही.",
    },
    "Marked as read.": {"hi": "पढ़ा हुआ चिह्नित किया गया।", "mr": "वाचलेले म्हणून चिन्हांकित केले."},
    # NGO dashboard
    "Your NGO verification is pending. An administrator will review the details you submitted. You cannot accept donations until verified.": {
        "hi": "आपका NGO सत्यापन लंबित है। एक प्रशासक आपके जमा किए विवरण की समीक्षा करेगा। सत्यापित होने तक आप दान स्वीकार नहीं कर सकते।",
        "mr": "तुमची NGO पडताळणी प्रलंबित आहे. प्रशासक तुम्ही सादर केलेल्या तपशिलाची तपासणी करेल. पडताळणी होईपर्यंत तुम्ही देणगी स्वीकारू शकत नाही.",
    },
    "Your NGO is verified.": {"hi": "आपका NGO सत्यापित है।", "mr": "तुमचे NGO पडताळणी झाले आहे."},
    "Your NGO verification was rejected.": {
        "hi": "आपका NGO सत्यापन अस्वीकार कर दिया गया था।",
        "mr": "तुमची NGO पडताळणी नाकारली गेली होती.",
    },
    "Only verified NGOs can browse and accept donations.": {
        "hi": "केवल सत्यापित NGOs ही दान ब्राउज़ और स्वीकार कर सकते हैं।",
        "mr": "फक्त पडताळणी झालेले NGO देणगी पाहू आणि स्वीकारू शकतात.",
    },
    "Available donations": {"hi": "उपलब्ध दान", "mr": "उपलब्ध देणगी"},
    "My allocations": {"hi": "मेरे आवंटन", "mr": "माझे वाटप"},
    "NGO activity summary": {"hi": "NGO गतिविधि सारांश", "mr": "NGO कार्याचा सारांश"},
    "Accepted donations": {"hi": "स्वीकार किए दान", "mr": "स्वीकारलेल्या देणगी"},
    "Scheduled pickups": {"hi": "निर्धारित पिकअप", "mr": "निश्चित पिकअप"},
    "Completed collections": {"hi": "पूर्ण संग्रह", "mr": "पूर्ण संग्रह"},
    "Collected quantity": {"hi": "एकत्रित मात्रा", "mr": "गोळा केलेले प्रमाण"},
    "Distributed quantity": {"hi": "वितरित मात्रा", "mr": "वाटप केलेले प्रमाण"},
    "Capacity": {"hi": "क्षमता", "mr": "क्षमता"},
    "Open capacity": {"hi": "खुली क्षमता", "mr": "मोकळी क्षमता"},
    "Accepting donations": {"hi": "दान स्वीकार कर रहे हैं", "mr": "देणगी स्वीकारत आहे"},
    "Filter by food type": {"hi": "भोजन प्रकार से फ़िल्टर करें", "mr": "अन्नाच्या प्रकारानुसार गाळणी"},
    "Minimum quantity": {"hi": "न्यूनतम मात्रा", "mr": "किमान प्रमाण"},
    "Maximum distance (km)": {"hi": "अधिकतम दूरी (किमी)", "mr": "कमाल अंतर (किमी)"},
    "Recommended Donations": {"hi": "अनुशंसित दान", "mr": "शिफारस केलेल्या देणगी"},
    "Refresh recommendations": {"hi": "सुझाव रीफ़्रेश करें", "mr": "शिफारसी रिफ्रेश करा"},
    "No matching donations are available for your NGO right now.": {
        "hi": "अभी आपके NGO के लिए कोई मिलान वाला दान उपलब्ध नहीं है।",
        "mr": "सध्या तुमच्या NGO साठी जुळणारी देणगी उपलब्ध नाही.",
    },
    "All available donations": {"hi": "सभी उपलब्ध दान", "mr": "सर्व उपलब्ध देणगी"},
    "No available donations match your filters.": {
        "hi": "आपके फ़िल्टर से कोई उपलब्ध दान मेल नहीं खाता।",
        "mr": "तुमच्या गाळणीशी जुळणारी उपलब्ध देणगी नाही.",
    },
    "Quantity remaining": {"hi": "शेष मात्रा", "mr": "उरलेले प्रमाण"},
    "Prepared": {"hi": "तैयार किया गया", "mr": "तयार केले"},
    "Last consumption": {"hi": "अंतिम उपभोग", "mr": "शेवटचा वापर"},
    "Coordinates": {"hi": "निर्देशांक", "mr": "निर्देशांक"},
    "Handling instructions": {"hi": "संभाल निर्देश", "mr": "हाताळणी सूचना"},
    "Accept donation": {"hi": "दान स्वीकार करें", "mr": "देणगी स्वीकारा"},
    "Quantity to accept": {"hi": "स्वीकार करने की मात्रा", "mr": "स्वीकार करायचे प्रमाण"},
    "Estimated portions (optional)": {
        "hi": "अनुमानित भाग (वैकल्पिक)",
        "mr": "अंदाजित भाग (ऐच्छिक)",
    },
    "No allocations found.": {"hi": "कोई आवंटन नहीं मिला।", "mr": "कोणतेही वाटप सापडले नाही."},
    "Accepted at": {"hi": "स्वीकार समय", "mr": "स्वीकार वेळ"},
    "Pickup scheduled": {"hi": "पिकअप निर्धारित", "mr": "पिकअप निश्चित"},
    "Collected at": {"hi": "एकत्रित समय", "mr": "गोळा केल्याची वेळ"},
    "Distributed at": {"hi": "वितरित समय", "mr": "वाटपाची वेळ"},
    "Cancellation reason": {"hi": "रद्द करणे का कारण", "mr": "रद्द करण्याचे कारण"},
    "Pickup date and time": {"hi": "पिकअप तारीख और समय", "mr": "पिकअप तारीख आणि वेळ"},
    "Schedule pickup": {"hi": "पिकअप निर्धारित करें", "mr": "पिकअप निश्चित करा"},
    "Cancel allocation": {"hi": "आवंटन रद्द करें", "mr": "वाटप रद्द करा"},
    "Actual collected quantity (optional)": {
        "hi": "वास्तविक एकत्रित मात्रा (वैकल्पिक)",
        "mr": "प्रत्यक्ष गोळा केलेले प्रमाण (ऐच्छिक)",
    },
    "Mark as collected": {"hi": "एकत्रित चिह्नित करें", "mr": "गोळा केले म्हणून चिन्हांकित करा"},
    "Mark as distributed": {"hi": "वितरित चिह्नित करें", "mr": "वाटप झाले म्हणून चिन्हांकित करा"},
    "Pickup scheduled.": {"hi": "पिकअप निर्धारित किया गया।", "mr": "पिकअप निश्चित केले."},
    "Allocation cancelled.": {"hi": "आवंटन रद्द किया गया।", "mr": "वाटप रद्द केले."},
    "Marked as collected.": {"hi": "एकत्रित चिह्नित किया गया।", "mr": "गोळा केले म्हणून चिन्हांकित केले."},
    "Marked as distributed.": {"hi": "वितरित चिह्नित किया गया।", "mr": "वाटप झाले म्हणून चिन्हांकित केले."},
    "NGO profile": {"hi": "NGO प्रोफ़ाइल", "mr": "NGO प्रोफाइल"},
    "Verification status": {"hi": "सत्यापन स्थिति", "mr": "पडताळणी स्थिती"},
    "Verification notes": {"hi": "सत्यापन टिप्पणियाँ", "mr": "पडताळणी टिप्पण्या"},
    "Profile editing is available after verification.": {
        "hi": "सत्यापन के बाद प्रोफ़ाइल संपादन उपलब्ध है।",
        "mr": "पडताळणी नंतर प्रोफाइल संपादन उपलब्ध आहे.",
    },
    "Edit profile": {"hi": "प्रोफ़ाइल संपादित करें", "mr": "प्रोफाइल संपादित करा"},
    "Save profile": {"hi": "प्रोफ़ाइल सहेजें", "mr": "प्रोफाइल जतन करा"},
    "Profile updated.": {"hi": "प्रोफ़ाइल अपडेट हुई।", "mr": "प्रोफाइल अद्यतनित झाले."},
    # Admin dashboard
    "Admin dashboard": {"hi": "प्रशासक डैशबोर्ड", "mr": "प्रशासक डॅशबोर्ड"},
    "Administrator account is active.": {
        "hi": "प्रशासक खाता सक्रिय है।",
        "mr": "प्रशासक खाते सक्रिय आहे.",
    },
    "NGO verification": {"hi": "NGO सत्यापन", "mr": "NGO पडताळणी"},
    "User statistics": {"hi": "उपयोगकर्ता आँकड़े", "mr": "वापरकर्ता आकडेवारी"},
    "Total users": {"hi": "कुल उपयोगकर्ता", "mr": "एकूण वापरकर्ते"},
    "Donors": {"hi": "दानदाता", "mr": "देणगीदार"},
    "NGOs": {"hi": "NGOs", "mr": "NGOs"},
    "Admins": {"hi": "प्रशासक", "mr": "प्रशासक"},
    "Donation statistics": {"hi": "दान आँकड़े", "mr": "देणगी आकडेवारी"},
    "Total donations": {"hi": "कुल दान", "mr": "एकूण देणगी"},
    "Allocation statistics": {"hi": "आवंटन आँकड़े", "mr": "वाटप आकडेवारी"},
    "Total allocations": {"hi": "कुल आवंटन", "mr": "एकूण वाटप"},
    "Charts": {"hi": "चार्ट", "mr": "आलेख"},
    "Charts could not be rendered.": {
        "hi": "चार्ट प्रदर्शित नहीं हो सके।",
        "mr": "आलेख दाखवता आले नाहीत.",
    },
    "Pending NGO applications": {"hi": "लंबित NGO आवेदन", "mr": "प्रलंबित NGO अर्ज"},
    "No pending NGO applications.": {"hi": "कोई लंबित NGO आवेदन नहीं है।", "mr": "कोणताही प्रलंबित NGO अर्ज नाही."},
    "Approve": {"hi": "स्वीकृत करें", "mr": "मंजूर करा"},
    "Reject": {"hi": "अस्वीकार करें", "mr": "नाकारा"},
    "Rejection reason": {"hi": "अस्वीकृति का कारण", "mr": "नकाराचे कारण"},
    "NGO approved.": {"hi": "NGO स्वीकृत किया गया।", "mr": "NGO मंजूर केले."},
    "NGO rejected.": {"hi": "NGO अस्वीकार किया गया।", "mr": "NGO नाकारले."},
    "Verified NGOs": {"hi": "सत्यापित NGOs", "mr": "पडताळणी झालेले NGO"},
    "No verified NGOs.": {"hi": "कोई सत्यापित NGO नहीं है।", "mr": "पडताळणी झालेले NGO नाहीत."},
    "Rejected NGOs": {"hi": "अस्वीकृत NGOs", "mr": "नाकारलेले NGO"},
    "No rejected NGOs.": {"hi": "कोई अस्वीकृत NGO नहीं है।", "mr": "नाकारलेले NGO नाहीत."},
    "Registered users": {"hi": "पंजीकृत उपयोगकर्ता", "mr": "नोंदणीकृत वापरकर्ते"},
    "Filter by role": {"hi": "भूमिका से फ़िल्टर करें", "mr": "भूमिकेनुसार गाळणी"},
    "No users found.": {"hi": "कोई उपयोगकर्ता नहीं मिला।", "mr": "कोणताही वापरकर्ता सापडला नाही."},
    "Deactivate": {"hi": "निष्क्रिय करें", "mr": "निष्क्रिय करा"},
    "Activate": {"hi": "सक्रिय करें", "mr": "सक्रिय करा"},
    "User status updated.": {"hi": "उपयोगकर्ता स्थिति अपडेट हुई।", "mr": "वापरकर्ता स्थिती अद्यतनित झाली."},
    "All donations": {"hi": "सभी दान", "mr": "सर्व देणगी"},
    "No donations found.": {"hi": "कोई दान नहीं मिला।", "mr": "कोणतीही देणगी सापडली नाही."},
    "All allocations": {"hi": "सभी आवंटन", "mr": "सर्व वाटप"},
    "Donation matching": {"hi": "दान मिलान", "mr": "देणगी जुळवणी"},
    "Show matching NGOs": {"hi": "मिलान वाले NGOs दिखाएँ", "mr": "जुळणारे NGO दाखवा"},
    "Donation details": {"hi": "दान विवरण", "mr": "देणगी तपशील"},
    "Ranked eligible NGOs": {"hi": "रैंक किए गए योग्य NGOs", "mr": "क्रमांकित पात्र NGO"},
    "Select a donation": {"hi": "एक दान चुनें", "mr": "देणगी निवडा"},
    # Map
    "Interactive map": {"hi": "इंटरैक्टिव नक्शा", "mr": "परस्परसंवादी नकाशा"},
    "Map filters": {"hi": "नक्शा फ़िल्टर", "mr": "नकाशा गाळणी"},
    "Show donations": {"hi": "दान दिखाएँ", "mr": "देणगी दाखवा"},
    "Show NGOs": {"hi": "NGOs दिखाएँ", "mr": "NGO दाखवा"},
    "Show service areas": {"hi": "सेवा क्षेत्र दिखाएँ", "mr": "सेवा क्षेत्रे दाखवा"},
    "Pickup locations": {"hi": "पिकअप स्थान", "mr": "पिकअप ठिकाणे"},
    "NGO locations": {"hi": "NGO स्थान", "mr": "NGO ठिकाणे"},
    "Location picker": {"hi": "स्थान चयन", "mr": "स्थान निवड"},
    "Click on the map to pick coordinates. Use the location button on the map to center it on your current position (the browser asks for permission).": {
        "hi": "निर्देशांक चुनने के लिए नक्शे पर क्लिक करें। अपनी वर्तमान स्थिति पर केंद्रित करने के लिए नक्शे पर स्थान बटन का उपयोग करें (ब्राउज़र अनुमति माँगता है)।",
        "mr": "निर्देशांक निवडण्यासाठी नकाशावर क्लिक करा. तुमच्या सध्याच्या स्थानावर केंद्रित करण्यासाठी नकाशावरील स्थान बटन वापरा (ब्राउझर परवानगी मागतो).",
    },
    "Picked coordinates": {"hi": "चुने गए निर्देशांक", "mr": "निवडलेले निर्देशांक"},
    "Use for new donation": {"hi": "नए दान के लिए उपयोग करें", "mr": "नवीन देणगीसाठी वापरा"},
    "Use for NGO profile": {"hi": "NGO प्रोफ़ाइल के लिए उपयोग करें", "mr": "NGO प्रोफाइलसाठी वापरा"},
    "Coordinates applied to the Create donation form.": {
        "hi": "निर्देशांक 'दान बनाएँ' फ़ॉर्म में लागू किए गए।",
        "mr": "निर्देशांक 'देणगी तयार करा' फॉर्ममध्ये लागू केले.",
    },
    "Coordinates applied to the NGO profile form.": {
        "hi": "निर्देशांक NGO प्रोफ़ाइल फ़ॉर्म में लागू किए गए।",
        "mr": "निर्देशांक NGO प्रोफाइल फॉर्ममध्ये लागू केले.",
    },
    "Map is empty. Add donations or NGOs to see markers.": {
        "hi": "नक्शा खाली है। मार्कर देखने के लिए दान या NGOs जोड़ें।",
        "mr": "नकाशा रिकामा आहे. मार्कर पाहण्यासाठी देणगी किंवा NGO जोडा.",
    },
    "No coordinates to show yet.": {
        "hi": "दिखाने के लिए अभी कोई निर्देशांक नहीं हैं।",
        "mr": "दाखवण्यासाठी अजून निर्देशांक नाहीत.",
    },
    "Signed in as": {"hi": "इस रूप में साइन इन:", "mr": "या खात्याने लॉग इन:"},
    "Category": {"hi": "श्रेणी", "mr": "श्रेणी"},
    "Available quantity": {"hi": "उपलब्ध मात्रा", "mr": "उपलब्ध प्रमाण"},
    "Remaining portions": {"hi": "शेष भाग", "mr": "उरलेले भाग"},
    "Pickup location": {"hi": "पिकअप स्थान", "mr": "पिकअप ठिकाण"},
    "Last consumption time": {"hi": "अंतिम उपभोग समय", "mr": "शेवटच्या वापराची वेळ"},
    "Why this score?": {"hi": "यह स्कोर क्यों?", "mr": "हे गुण का?"},
    "You have no open donations to match.": {
        "hi": "मिलान के लिए आपका कोई खुला दान नहीं है।",
        "mr": "जुळवणीसाठी तुमची कोणतीही खुली देणगी नाही.",
    },
    "The donation could not be saved. Please try again.": {
        "hi": "दान सहेजा नहीं जा सका। कृपया फिर से प्रयास करें।",
        "mr": "देणगी जतन करता आली नाही. कृपया पुन्हा प्रयत्न करा.",
    },
    "Could not load allocations.": {
        "hi": "आवंटन लोड नहीं हो सके।",
        "mr": "वाटप लोड करता आले नाही.",
    },
    "Could not update profile.": {
        "hi": "प्रोफ़ाइल अपडेट नहीं हो सकी।",
        "mr": "प्रोफाइल अद्यतनित करता आले नाही.",
    },
    "Could not load map data.": {
        "hi": "नक्शा डेटा लोड नहीं हो सका।",
        "mr": "नकाशा डेटा लोड करता आला नाही.",
    },
    "Only within my service area": {
        "hi": "केवल मेरे सेवा क्षेत्र में",
        "mr": "फक्त माझ्या सेवा क्षेत्रात",
    },
    "Show map": {"hi": "नक्शा दिखाएँ", "mr": "नकाशा दाखवा"},
    "Load the interactive map to see pickup points and NGO locations.": {
        "hi": "पिकअप स्थान और NGO स्थान देखने के लिए इंटरैक्टिव नक्शा लोड करें।",
        "mr": "पिकअप ठिकाणे आणि NGO ठिकाणे पाहण्यासाठी परस्परसंवादी नकाशा लोड करा.",
    },
    "Date": {"hi": "तारीख", "mr": "तारीख"},
    "Hour": {"hi": "घंटा", "mr": "तास"},
    "Minute": {"hi": "मिनट", "mr": "मिनिट"},
    "AM/PM": {"hi": "AM/PM", "mr": "AM/PM"},
    "How FoodBridge Matching Works": {
        "hi": "FoodBridge मिलान कैसे काम करता है",
        "mr": "FoodBridge जुळवणी कशी काम करते",
    },
    "FoodBridge connects surplus food from donors with NGOs that can collect and distribute it.": {
        "hi": "FoodBridge दानदाताओं के अतिरिक्त भोजन को एकत्रित और वितरित करने वाले NGOs से जोड़ता है।",
        "mr": "FoodBridge देणगीदारांचे अतिरिक्त अन्न एकत्रित आणि वाटप करू शकणाऱ्या NGO सोबत जोडते.",
    },
    "Donor creates a donation.": {"hi": "दानदाता एक दान बनाता है।", "mr": "देणगीदार देणगी तयार करतो."},
    "The donor enters food details, quantity, category, preparation time, last consumption time, pickup address and location. The donation is saved and becomes available to eligible NGOs.": {
        "hi": "दानदाता भोजन विवरण, मात्रा, श्रेणी, तैयारी समय, अंतिम उपभोग समय, पिकअप पता और स्थान दर्ज करता है। दान सहेजा जाता है और योग्य NGOs के लिए उपलब्ध होता है।",
        "mr": "देणगीदार अन्न तपशील, प्रमाण, श्रेणी, तयारी वेळ, शेवटचा वापर वेळ, पिकअप पत्ता आणि स्थान टाकतो. देणगी जतन होते आणि पात्र NGO साठी उपलब्ध होते.",
    },
    "Suitable NGOs are identified.": {"hi": "योग्य NGOs की पहचान की जाती है।", "mr": "पात्र NGO ओळखले जातात."},
    "FoodBridge checks NGO verification status, location and distance from the pickup point, service area, food category, quantity and available capacity.": {
        "hi": "FoodBridge NGO सत्यापन स्थिति, पिकअप स्थान से स्थान और दूरी, सेवा क्षेत्र, भोजन श्रेणी, मात्रा और उपलब्ध क्षमता जांचता है।",
        "mr": "FoodBridge NGO पडताळणी स्थिती, पिकअप ठिकाणापासून स्थान आणि अंतर, सेवा क्षेत्र, अन्न श्रेणी, प्रमाण आणि उपलब्ध क्षमता तपासते.",
    },
    "Donations are matched or recommended.": {"hi": "दान मिलान या अनुशंसित किए जाते हैं।", "mr": "देणगी जुळवल्या किंवा शिफारस केल्या जातात."},
    "The matching service ranks NGOs using distance, urgency and capacity. It shows why an NGO is recommended. Matching is rule-based, not AI decision making.": {
        "hi": "मिलान सेवा दूरी, तात्कालिकता और क्षमता का उपयोग करके NGOs को रैंक करती है। यह दिखाता है कि NGO क्यों अनुशंसित है। मिलान नियम-आधारित है, AI निर्णय नहीं।",
        "mr": "जुळवणी सेवा अंतर, तातडी आणि क्षमता वापरून NGO रँक करते. NGO का शिफारस केला आहे हे दाखवते. जुळवणी नियम-आधारित आहे, AI निर्णय नाही.",
    },
    "NGO accepts a donation.": {"hi": "NGO एक दान स्वीकार करता है।", "mr": "NGO देणगी स्वीकारतो."},
    "A verified NGO reviews available and recommended donations and accepts an eligible donation. FoodBridge prevents two NGOs from accepting the same remaining quantity.": {
        "hi": "एक सत्यापित NGO उपलब्ध और अनुशंसित दान की समीक्षा करता है और योग्य दान स्वीकार करता है। FoodBridge दो NGOs को एक ही शेष मात्रा स्वीकार करने से रोकता है।",
        "mr": "पडताळणी झालेला NGO उपलब्ध आणि शिफारस केलेल्या देणगीची तपासणी करतो आणि पात्र देणगी स्वीकारतो. FoodBridge दोन NGO ला एकाच उरलेल्या प्रमाणात स्वीकार करण्यापासून रोखते.",
    },
    "Pickup and distribution are coordinated.": {"hi": "पिकअप और वितरण समन्वित किए जाते हैं।", "mr": "पिकअप आणि वाटप समन्वयित केले जातात."},
    "Donor and NGO can view pickup information. The NGO coordinates collection and updates collection and distribution status.": {
        "hi": "दानदाता और NGO पिकअप जानकारी देख सकते हैं। NGO संग्रह समन्वय करता है और संग्रह तथा वितरण स्थिति अपडेट करता है।",
        "mr": "देणगीदार आणि NGO पिकअप माहिती पाहू शकतात. NGO संग्रह समन्वय करतो आणि संग्रह तसेच वाटप स्थिती अद्यतनित करतो.",
    },
    "User statistics": {"hi": "उपयोगकर्ता आँकड़े", "mr": "वापरकर्ता आकडेवारी"},
    "Total users": {"hi": "कुल उपयोगकर्ता", "mr": "एकूण वापरकर्ते"},
    "Donors": {"hi": "दानदाता", "mr": "देणगीदार"},
    "NGOs": {"hi": "NGO", "mr": "NGO"},
    "Admins": {"hi": "प्रशासक", "mr": "प्रशासक"},
    "NGO verification": {"hi": "NGO सत्यापन", "mr": "NGO पडताळणी"},
    "Pending": {"hi": "लंबित", "mr": "प्रलंबित"},
    "Verified": {"hi": "सत्यापित", "mr": "पडताळणी झालेले"},
    "Rejected": {"hi": "अस्वीकृत", "mr": "नाकारलेले"},
    "Donation statistics": {"hi": "दान आँकड़े", "mr": "देणगी आकडेवारी"},
    "Total donations": {"hi": "कुल दान", "mr": "एकूण देणगी"},
    "Available": {"hi": "उपलब्ध", "mr": "उपलब्ध"},
    "Partially allocated": {"hi": "आंशिक रूप से आवंटित", "mr": "अंशतः वाटप"},
    "Fully allocated": {"hi": "पूरी तरह आवंटित", "mr": "पूर्ण वाटप"},
    "Distributed": {"hi": "वितरित", "mr": "वाटप"},
    "Expired": {"hi": "समाप्त", "mr": "कालबाह्य"},
    "Cancelled": {"hi": "रद्द", "mr": "रद्द"},
    "Allocation statistics": {"hi": "आवंटन आँकड़े", "mr": "वाटप आकडेवारी"},
    "Total allocations": {"hi": "कुल आवंटन", "mr": "एकूण वाटप"},
    "Could not load donations.": {"hi": "दान लोड नहीं हो सके।", "mr": "देणगी लोड होऊ शकल्या नाहीत."},
    "Could not schedule pickup.": {"hi": "पिकअप शेड्यूल नहीं हो सका।", "mr": "पिकअप शेड्यूल होऊ शकले नाही."},
    "Pickup scheduled.": {"hi": "पिकअप शेड्यूल हुआ।", "mr": "पिकअप शेड्यूल झाले."},
    "Could not mark as collected.": {"hi": "संग्रहित चिह्नित नहीं हो सका।", "mr": "संग्रहित चिह्नित होऊ शकले नाही."},
    "Marked as collected.": {"hi": "संग्रहित चिह्नित।", "mr": "संग्रहित चिह्नित."},
    "Could not mark as distributed.": {"hi": "वितरित चिह्नित नहीं हो सका।", "mr": "वाटप चिह्नित होऊ शकले नाही."},
    "The changes could not be saved. Please try again.": {"hi": "बदल सहेज नहीं जा सके। कृपया पुनः प्रयास करें।", "mr": "बदल जतन होऊ शकले नाहीत. कृपया पुन्हा प्रयत्न करा."},
    "Donation updated.": {"hi": "दान अपडेट हुआ।", "mr": "देणगी अद्यतनित झाली."},
    "The donation could not be cancelled. Please try again.": {"hi": "दान रद्द नहीं हो सका। कृपया पुनः प्रयास करें।", "mr": "देणगी रद्द होऊ शकली नाही. कृपया पुन्हा प्रयत्न करा."},
    "Donation cancelled.": {"hi": "दान रद्द हुआ।", "mr": "देणगी रद्द झाली."},
    "Could not cancel allocation.": {"hi": "आवंटन रद्द नहीं हो सका।", "mr": "वाटप रद्द होऊ शकले नाही."},
    "Allocation cancelled.": {"hi": "आवंटन रद्द हुआ।", "mr": "वाटप रद्द झाले."},
    "The donation could not be accepted. Please try again.": {"hi": "दान स्वीकार नहीं हो सका। कृपया पुनः प्रयास करें।", "mr": "देणगी स्वीकार होऊ शकली नाही. कृपया पुन्हा प्रयत्न करा."},
    "Donation accepted (allocation #": {"hi": "दान स्वीकार हुआ (आवंटन #", "mr": "देणगी स्वीकारली (वाटप #"},
    "Score details are not available.": {"hi": "स्कोर विवरण उपलब्ध नहीं है।", "mr": "स्कोर तपशील उपलब्ध नाहीत."},
    "Edit donation": {"hi": "दान संपादित करें", "mr": "देणगी संपादित करा"},
    "Could not load dashboard statistics.": {"hi": "डैशबोर्ड आँकड़े लोड नहीं हो सके।", "mr": "डॅशबोर्ड आकडेवारी लोड होऊ शकली नाही."},
    # Remaining UI labels, messages and validation text
    "The database is not reachable right now. Please try again in a moment.": {
        "hi": "डेटाबेस अभी पहुँच से बाहर है। कृपया थोड़ी देर में फिर से प्रयास करें।",
        "mr": "डेटाबेस आत्ता उपलब्ध नाही. कृपया थोड्या वेळाने पुन्हा प्रयत्न करा.",
    },
    "The app is not configured yet. Add DATABASE_URL to the app secrets or to the local .env file.": {
        "hi": "ऐप अभी सेट नहीं है। ऐप सीक्रेट्स या स्थानीय .env फ़ाइल में DATABASE_URL जोड़ें।",
        "mr": "अॅप अजून सेट केलेले नाही. अॅप सीक्रेट्स किंवा स्थानिक .env फाइलमध्ये DATABASE_URL जोडा.",
    },
    "At least 8 characters. Include one letter and one number. Maximum 72 bytes.": {
        "hi": "कम से कम 8 अक्षर। एक अक्षर और एक संख्या शामिल करें। अधिकतम 72 बाइट।",
        "mr": "किमान 8 अक्षरे. एक अक्षर आणि एक अंक समाविष्ट करा. कमाल 72 बाइट.",
    },
    "FoodBridge helps coordinate food donations. FoodBridge does not certify food safety. The donor is responsible for safe storage and handling of the food. NGOs should check the food before distribution.": {
        "hi": "FoodBridge भोजन दान के समन्वय में मदद करता है। FoodBridge भोजन सुरक्षा प्रमाणित नहीं करता। भोजन के सुरक्षित भंडारण और संभाल की जिम्मेदारी दानदाता की है। NGOs को वितरण से पहले भोजन जाँचना चाहिए।",
        "mr": "FoodBridge अन्नदान समन्वयास मदत करते. FoodBridge अन्न सुरक्षा प्रमाणित करत नाही. अन्नाची सुरक्षित साठवण आणि हाताळणीची जबाबदारी देणगीदाराची आहे. NGO ने वाटपापूर्वी अन्न तपासावे.",
    },
    "From Google Maps: right-click the pickup point and copy the coordinates.": {
        "hi": "Google Maps से: पिकअप स्थान पर राइट-क्लिक करें और निर्देशांक कॉपी करें।",
        "mr": "Google Maps वरून: पिकअप ठिकाणावर राइट-क्लिक करा आणि निर्देशांक कॉपी करा.",
    },
    "From Google Maps: right-click the NGO location and copy the coordinates.": {
        "hi": "Google Maps से: NGO स्थान पर राइट-क्लिक करें और निर्देशांक कॉपी करें।",
        "mr": "Google Maps वरून: NGO ठिकाणावर राइट-क्लिक करा आणि निर्देशांक कॉपी करा.",
    },
    "Add your registration authority, date of registration and any other details the administrator should check.": {
        "hi": "अपना पंजीकरण प्राधिकरण, पंजीकरण की तारीख और प्रशासक को जाँचने के लिए कोई अन्य विवरण जोड़ें।",
        "mr": "तुमचे नोंदणी प्राधिकरण, नोंदणीची तारीख आणि प्रशासकाने तपासावेत असे इतर तपशील जोडा.",
    },
    "Not available": {"hi": "उपलब्ध नहीं", "mr": "उपलब्ध नाही"},
    "Estimate not available": {"hi": "अनुमान उपलब्ध नहीं", "mr": "अंदाज उपलब्ध नाही"},
    "Less than 1 minute (straight-line estimate at 30 km/h; not road navigation)": {
        "hi": "1 मिनट से कम (30 किमी/घंटा पर सीधी-रेखा अनुमान; सड़क नेविगेशन नहीं)",
        "mr": "1 मिनिटापेक्षा कमी (30 किमी/तासावर सरळ रेषेचा अंदाज; रस्ता नेव्हिगेशन नाही)",
    },
    "About {minutes:.0f} minutes (straight-line estimate at 30 km/h; not road navigation)": {
        "hi": "लगभग {minutes:.0f} मिनट (30 किमी/घंटा पर सीधी-रेखा अनुमान; सड़क नेविगेशन नहीं)",
        "mr": "सुमारे {minutes:.0f} मिनिटे (30 किमी/तासावर सरळ रेषेचा अंदाज; रस्ता नेव्हिगेशन नाही)",
    },
    "portions": {"hi": "भाग", "mr": "भाग"},
    "Location not provided": {"hi": "स्थान नहीं दिया गया", "mr": "स्थान दिलेले नाही"},
    "Accept recommended donation": {"hi": "अनुशंसित दान स्वीकार करें", "mr": "शिफारस केलेली देणगी स्वीकारा"},
    "{count} eligible NGO(s) found, ranked by priority score.": {
        "hi": "{count} योग्य NGO मिले, प्राथमिकता स्कोर के अनुसार क्रमबद्ध।",
        "mr": "{count} पात्र NGO सापडले, प्राधान्य गुणानुसार क्रमवार.",
    },
    "Food handling and storage: keep hot food hot and cold food cold. Store food in clean, covered containers. Refrigerate leftovers quickly. Enter the real preparation time and a safe last consumption time.": {
        "hi": "भोजन संभाल और भंडारण: गर्म भोजन गर्म और ठंडा भोजन ठंडा रखें। भोजन को साफ, ढके कंटेनर में रखें। बचा खाना जल्दी फ्रिज में रखें। वास्तविक तैयारी समय और सुरक्षित अंतिम उपभोग समय दर्ज करें।",
        "mr": "अन्न हाताळणी आणि साठवण: गरम अन्न गरम आणि थंड अन्न थंड ठेवा. अन्न स्वच्छ, झाकलेल्या डब्यात ठेवा. उरलेले अन्न लवकर फ्रिजमध्ये ठेवा. प्रत्यक्ष तयारीची वेळ आणि सुरक्षित शेवटच्या वापराची वेळ टाका.",
    },
    "Used later to match NGO daily capacity. If empty, the quantity value is used.": {
        "hi": "NGO की दैनिक क्षमता से मिलान के लिए बाद में उपयोग होता है। खाली छोड़ने पर मात्रा का मान उपयोग होता है।",
        "mr": "NGO च्या दैनिक क्षमतेशी जुळवणीसाठी नंतर वापरले जाते. रिकामे ठेवल्यास प्रमाणाचे मूल्य वापरले जाते.",
    },
    "The image is resized and compressed before it is saved.": {
        "hi": "छवि सहेजने से पहले आकार बदली और संपीड़ित की जाती है।",
        "mr": "प्रतिमा जतन करण्यापूर्वी आकार बदलली आणि संकुचित केली जाते.",
    },
    "Example: Keep refrigerated below 5 C in a covered container.": {
        "hi": "उदाहरण: ढके कंटेनर में 5 C से नीचे फ्रिज में रखें।",
        "mr": "उदाहरण: झाकलेल्या डब्यात 5 C पेक्षा कमी तापमानात फ्रिजमध्ये ठेवा.",
    },
    "Example: Reheat before serving. Contains nuts.": {
        "hi": "उदाहरण: परोसने से पहले गर्म करें। इसमें मेवे हैं।",
        "mr": "उदाहरण: वाढण्यापूर्वी गरम करा. यात सुका मेवा आहे.",
    },
    "Donation #{donation_id} ({food_name}) posted with status '{status}'. Open the 'My donations' tab to see it.": {
        "hi": "दान #{donation_id} ({food_name}) '{status}' स्थिति के साथ पोस्ट हुआ। इसे देखने के लिए 'मेरे दान' टैब खोलें।",
        "mr": "देणगी #{donation_id} ({food_name}) '{status}' स्थितीसह पोस्ट झाली. ती पाहण्यासाठी 'माझ्या देणग्या' टॅब उघडा.",
    },
    "remaining of": {"hi": "शेष, कुल", "mr": "उरलेले, एकूण"},
    "Description": {"hi": "विवरण", "mr": "वर्णन"},
    "coordinates": {"hi": "निर्देशांक", "mr": "निर्देशांक"},
    "Contact": {"hi": "संपर्क", "mr": "संपर्क"},
    "Donation image": {"hi": "दान की छवि", "mr": "देणगीची प्रतिमा"},
    "Ignored when the unit is portions. Empty means use the quantity.": {
        "hi": "जब इकाई भाग हो तो यह अनदेखा होता है। खाली का अर्थ है मात्रा का उपयोग करें।",
        "mr": "एकक भाग असताना हे दुर्लक्षित होते. रिकामे म्हणजे प्रमाण वापरा.",
    },
    "Replace image (optional)": {"hi": "छवि बदलें (वैकल्पिक)", "mr": "प्रतिमा बदला (ऐच्छिक)"},
    "Remove current image": {"hi": "मौजूदा छवि हटाएँ", "mr": "सध्याची प्रतिमा काढा"},
    "Save changes": {"hi": "बदल सहेजें", "mr": "बदल जतन करा"},
    "Example: Food was kept for another use.": {
        "hi": "उदाहरण: भोजन किसी अन्य उपयोग के लिए रखा गया।",
        "mr": "उदाहरण: अन्न दुसऱ्या वापरासाठी ठेवले.",
    },
    "Cancel donation": {"hi": "दान रद्द करें", "mr": "देणगी रद्द करा"},
    "{count} donation(s) found.": {"hi": "{count} दान मिले।", "mr": "{count} देणग्या सापडल्या."},
    "This donation is {status}. It can no longer be edited or cancelled.": {
        "hi": "यह दान {status} है। इसे अब संपादित या रद्द नहीं किया जा सकता।",
        "mr": "ही देणगी {status} आहे. ती आता संपादित किंवा रद्द करता येणार नाही.",
    },
    "Pickup is already scheduled or completed for part of this donation, so it cannot be cancelled.": {
        "hi": "इस दान के कुछ हिस्से के लिए पिकअप पहले से निर्धारित या पूर्ण है, इसलिए इसे रद्द नहीं किया जा सकता।",
        "mr": "या देणगीच्या काही भागासाठी पिकअप आधीच निश्चित किंवा पूर्ण आहे, म्हणून ती रद्द करता येत नाही.",
    },
    "New": {"hi": "नया", "mr": "नवीन"},
    "Ranked by priority score: 40% distance, 40% urgency and 20% capacity. Travel time is a straight-line estimate only, not road navigation. Matching is a recommendation only; accepting still uses the normal allocation rules.": {
        "hi": "प्राथमिकता स्कोर से क्रमबद्ध: 40% दूरी, 40% तात्कालिकता और 20% क्षमता। यात्रा समय केवल सीधी-रेखा अनुमान है, सड़क नेविगेशन नहीं। मिलान केवल एक सुझाव है; स्वीकृति सामान्य आवंटन नियमों से होती है।",
        "mr": "प्राधान्य गुणानुसार क्रम: 40% अंतर, 40% तातडी आणि 20% क्षमता. प्रवास वेळ फक्त सरळ रेषेचा अंदाज आहे, रस्ता नेव्हिगेशन नाही. जुळवणी ही फक्त शिफारस आहे; स्वीकृती नेहमीच्या वाटप नियमांनुसार होते.",
    },
    "{count} recommended donation(s), highest priority first.": {
        "hi": "{count} अनुशंसित दान, उच्चतम प्राथमिकता पहले।",
        "mr": "{count} शिफारस केलेल्या देणग्या, सर्वाधिक प्राधान्य आधी.",
    },
    "remaining": {"hi": "शेष", "mr": "उरलेले"},
    "Daily capacity (portions)": {"hi": "दैनिक क्षमता (भाग)", "mr": "दैनिक क्षमता (भाग)"},
    "Allocations": {"hi": "आवंटन", "mr": "वाटप"},
    "Partial": {"hi": "आंशिक", "mr": "अंशतः"},
    "Full": {"hi": "पूर्ण", "mr": "पूर्ण"},
    "Count": {"hi": "संख्या", "mr": "संख्या"},
    "Distributed allocations": {"hi": "वितरित आवंटन", "mr": "वाटप झालेले आवंटन"},
    "Donation Status Distribution": {"hi": "दान स्थिति वितरण", "mr": "देणगी स्थिती वितरण"},
    "NGO Verification Status": {"hi": "NGO सत्यापन स्थिति", "mr": "NGO पडताळणी स्थिती"},
    "Could not load pending NGOs.": {"hi": "लंबित NGOs लोड नहीं हो सके।", "mr": "प्रलंबित NGO लोड करता आले नाहीत."},
    "Organization": {"hi": "संगठन", "mr": "संस्था"},
    "Could not approve NGO.": {"hi": "NGO स्वीकृत नहीं हो सका।", "mr": "NGO मंजूर करता आले नाही."},
    "Could not reject NGO.": {"hi": "NGO अस्वीकार नहीं हो सका।", "mr": "NGO नाकारता आले नाही."},
    "Could not load verified NGOs.": {"hi": "सत्यापित NGOs लोड नहीं हो सके।", "mr": "पडताळणी झालेले NGO लोड करता आले नाहीत."},
    "Could not load rejected NGOs.": {"hi": "अस्वीकृत NGOs लोड नहीं हो सके।", "mr": "नाकारलेले NGO लोड करता आले नाहीत."},
    "No reason": {"hi": "कोई कारण नहीं", "mr": "कारण नाही"},
    "Could not load users.": {"hi": "उपयोगकर्ता लोड नहीं हो सके।", "mr": "वापरकर्ते लोड करता आले नाहीत."},
    "{count} user(s) found.": {"hi": "{count} उपयोगकर्ता मिले।", "mr": "{count} वापरकर्ते सापडले."},
    "Created": {"hi": "बनाया गया", "mr": "तयार केले"},
    "Last login": {"hi": "अंतिम लॉगिन", "mr": "शेवटचे लॉगिन"},
    "Could not update user status.": {"hi": "उपयोगकर्ता स्थिति अपडेट नहीं हो सकी।", "mr": "वापरकर्ता स्थिती अद्यतनित करता आली नाही."},
    "Donor": {"hi": "दानदाता", "mr": "देणगीदार"},
    "NGO": {"hi": "NGO", "mr": "NGO"},
    "{count} allocation(s) found.": {"hi": "{count} आवंटन मिले।", "mr": "{count} वाटप सापडले."},
    "Matching is a recommendation only. It does not create an allocation. Only active, verified and eligible NGOs are shown.": {
        "hi": "मिलान केवल एक सुझाव है। यह आवंटन नहीं बनाता। केवल सक्रिय, सत्यापित और योग्य NGOs दिखाए जाते हैं।",
        "mr": "जुळवणी ही फक्त शिफारस आहे. ती वाटप तयार करत नाही. फक्त सक्रिय, पडताळणी झालेले आणि पात्र NGO दाखवले जातात.",
    },
    "No open donations are available for matching right now.": {
        "hi": "मिलान के लिए अभी कोई खुला दान उपलब्ध नहीं है।",
        "mr": "जुळवणीसाठी सध्या कोणतीही खुली देणगी उपलब्ध नाही.",
    },
    "Select a donation to inspect matching NGOs.": {
        "hi": "मिलान वाले NGOs देखने के लिए एक दान चुनें।",
        "mr": "जुळणारे NGO पाहण्यासाठी देणगी निवडा.",
    },
    "Listed portions": {"hi": "सूचीबद्ध भाग", "mr": "सूचीबद्ध भाग"},
    "Click 'Show matching NGOs' to see ranked eligible NGOs for this donation.": {
        "hi": "इस दान के लिए क्रमबद्ध योग्य NGOs देखने के लिए 'मिलान वाले NGOs दिखाएँ' पर क्लिक करें।",
        "mr": "या देणगीसाठी क्रमवार पात्र NGO पाहण्यासाठी 'जुळणारे NGO दाखवा' वर क्लिक करा.",
    },
    "Notifications could not be loaded. Please try again.": {
        "hi": "सूचनाएँ लोड नहीं हो सकीं। कृपया फिर से प्रयास करें।",
        "mr": "सूचना लोड करता आल्या नाहीत. कृपया पुन्हा प्रयत्न करा.",
    },
    "Notifications could not be updated. Please try again.": {
        "hi": "सूचनाएँ अपडेट नहीं हो सकीं। कृपया फिर से प्रयास करें।",
        "mr": "सूचना अद्यतनित करता आल्या नाहीत. कृपया पुन्हा प्रयत्न करा.",
    },
    "{count} notification(s) marked as read.": {
        "hi": "{count} सूचनाएँ पढ़ी हुई चिह्नित की गईं।",
        "mr": "{count} सूचना वाचलेल्या म्हणून चिन्हांकित केल्या.",
    },
    "{count} notification(s), newest first.": {
        "hi": "{count} सूचनाएँ, नवीनतम पहले।",
        "mr": "{count} सूचना, नवीनतम आधी.",
    },
    "Read at {time}": {"hi": "{time} को पढ़ा गया", "mr": "{time} रोजी वाचले"},
    "The notification could not be updated. Please try again.": {
        "hi": "सूचना अपडेट नहीं हो सकी। कृपया फिर से प्रयास करें।",
        "mr": "सूचना अद्यतनित करता आली नाही. कृपया पुन्हा प्रयत्न करा.",
    },
    "Your role dashboard will be added in the next stage.": {
        "hi": "आपका भूमिका डैशबोर्ड अगले चरण में जोड़ा जाएगा।",
        "mr": "तुमचे भूमिका डॅशबोर्ड पुढील टप्प्यात जोडले जाईल.",
    },
    # Service validation errors, permission errors and matching reasons
    "Address is required.": {"hi": "पता आवश्यक है।", "mr": "पत्ता आवश्यक आहे."},
    "Administrator accounts cannot be deactivated.": {
        "hi": "प्रशासक खाते निष्क्रिय नहीं किए जा सकते।",
        "mr": "प्रशासक खाती निष्क्रिय करता येत नाहीत.",
    },
    "Allocation not found.": {"hi": "आवंटन नहीं मिला।", "mr": "वाटप सापडले नाही."},
    "An NGO has already scheduled or completed pickup for part of this donation, so it cannot be cancelled.": {
        "hi": "एक NGO ने इस दान के एक हिस्से के लिए पिकअप पहले ही शेड्यूल या पूरा कर लिया है, इसलिए इसे रद्द नहीं किया जा सकता।",
        "mr": "एका NGO ने या देणगीच्या काही भागासाठी पिकअप आधीच नियोजित किंवा पूर्ण केला आहे, म्हणून ती रद्द करता येत नाही.",
    },
    "An NGO with this registration number already exists.": {
        "hi": "इस पंजीकरण संख्या वाला NGO पहले से मौजूद है।",
        "mr": "या नोंदणी क्रमांकाचे NGO आधीच अस्तित्वात आहे.",
    },
    "An account with this email already exists.": {
        "hi": "इस ईमेल वाला खाता पहले से मौजूद है।",
        "mr": "या ईमेलचे खाते आधीच अस्तित्वात आहे.",
    },
    "Average speed must be greater than zero.": {
        "hi": "औसत गति शून्य से अधिक होनी चाहिए।",
        "mr": "सरासरी वेग शून्यापेक्षा जास्त असणे आवश्यक आहे.",
    },
    "Capacity: open capacity {open:.1f} of {needed:.1f} portions needed; {score:.1f} of 100.": {
        "hi": "क्षमता: उपलब्ध क्षमता {open:.1f}, आवश्यक {needed:.1f} भागों में से; {score:.1f} / 100।",
        "mr": "क्षमता: उपलब्ध क्षमता {open:.1f}, आवश्यक {needed:.1f} भागांपैकी; {score:.1f} / 100.",
    },
    "Capacity: open capacity {open:.1f} portions covers the {needed:.1f} portions needed; {score:.1f} of 100.": {
        "hi": "क्षमता: उपलब्ध क्षमता {open:.1f} भाग, आवश्यक {needed:.1f} भागों को पूरा करती है; {score:.1f} / 100।",
        "mr": "क्षमता: उपलब्ध क्षमता {open:.1f} भाग, आवश्यक {needed:.1f} भाग पूर्ण करते; {score:.1f} / 100.",
    },
    "Capacity: portion data is missing or invalid; capacity score is not available and counts as 0 points.": {
        "hi": "क्षमता: भागों का डेटा गायब या अमान्य है; क्षमता स्कोर उपलब्ध नहीं है और 0 अंक माना जाता है।",
        "mr": "क्षमता: भागांचा डेटा अनुपलब्ध किंवा अवैध आहे; क्षमता स्कोर उपलब्ध नाही आणि 0 गुण मानले जातात.",
    },
    "Choose a new image or remove the image, not both.": {
        "hi": "नई छवि चुनें या छवि हटाएँ, दोनों नहीं।",
        "mr": "नवीन प्रतिमा निवडा किंवा प्रतिमा काढा, दोन्ही नको.",
    },
    "City must be 1 to 100 characters.": {
        "hi": "शहर 1 से 100 अक्षरों का होना चाहिए।",
        "mr": "शहर 1 ते 100 अक्षरांचे असणे आवश्यक आहे.",
    },
    "Collected quantity cannot exceed the accepted quantity of {quantity}.": {
        "hi": "एकत्र की गई मात्रा स्वीकृत मात्रा {quantity} से अधिक नहीं हो सकती।",
        "mr": "जमा केलेले प्रमाण स्वीकारलेल्या {quantity} प्रमाणापेक्षा जास्त असू शकत नाही.",
    },
    "Collected quantity must be a number.": {
        "hi": "एकत्र की गई मात्रा एक संख्या होनी चाहिए।",
        "mr": "जमा केलेले प्रमाण संख्या असणे आवश्यक आहे.",
    },
    "Collected quantity must be greater than zero.": {
        "hi": "एकत्र की गई मात्रा शून्य से अधिक होनी चाहिए।",
        "mr": "जमा केलेले प्रमाण शून्यापेक्षा जास्त असणे आवश्यक आहे.",
    },
    "Daily capacity must be greater than zero.": {
        "hi": "दैनिक क्षमता शून्य से अधिक होनी चाहिए।",
        "mr": "दैनिक क्षमता शून्यापेक्षा जास्त असणे आवश्यक आहे.",
    },
    "Distance cannot be negative.": {
        "hi": "दूरी ऋणात्मक नहीं हो सकती।",
        "mr": "अंतर ऋणात्मक असू शकत नाही.",
    },
    "Distance: {distance:.1f} km of {area:g} km service area; estimated travel {travel:.0f} minutes at {speed:g} km/h straight-line.": {
        "hi": "दूरी: सेवा क्षेत्र {area:g} किमी में से {distance:.1f} किमी; अनुमानित यात्रा समय {travel:.0f} मिनट, {speed:g} किमी/घंटा सीधी दूरी पर।",
        "mr": "अंतर: सेवा क्षेत्र {area:g} किमी पैकी {distance:.1f} किमी; अंदाजित प्रवास वेळ {travel:.0f} मिनिटे, {speed:g} किमी/तास सरळ रेषेत.",
    },
    "Donation has passed its last consumption time.": {
        "hi": "दान की अंतिम उपभोग समय सीमा बीत चुकी है।",
        "mr": "देणगीची शेवटची वापर वेळ उलटली आहे.",
    },
    "Donation not found.": {"hi": "दान नहीं मिला।", "mr": "देणगी सापडली नाही."},
    "Enter a valid email address.": {
        "hi": "मान्य ईमेल पता दर्ज करें।",
        "mr": "वैध ईमेल पत्ता प्रविष्ट करा.",
    },
    "Enter a valid phone number (7 to 15 digits, optional +).": {
        "hi": "मान्य फ़ोन नंबर दर्ज करें (7 से 15 अंक, वैकल्पिक +)।",
        "mr": "वैध फोन नंबर प्रविष्ट करा (7 ते 15 अंक, पर्यायी +).",
    },
    "Enter a valid pincode (3 to 10 letters or digits).": {
        "hi": "मान्य पिनकोड दर्ज करें (3 से 10 अक्षर या अंक)।",
        "mr": "वैध पिनकोड प्रविष्ट करा (3 ते 10 अक्षरे किंवा अंक).",
    },
    "Enter the real latitude and longitude, not 0, 0.": {
        "hi": "वास्तविक अक्षांश और देशांतर दर्ज करें, 0, 0 नहीं।",
        "mr": "वास्तविक अक्षांश आणि रेखांश प्रविष्ट करा, 0, 0 नाही.",
    },
    "Enter the real pickup latitude and longitude, not 0, 0.": {
        "hi": "वास्तविक पिकअप अक्षांश और देशांतर दर्ज करें, 0, 0 नहीं।",
        "mr": "वास्तविक पिकअप अक्षांश आणि रेखांश प्रविष्ट करा, 0, 0 नाही.",
    },
    "Estimated travel time is not enough to collect before the last consumption time.": {
        "hi": "अंतिम उपभोग समय से पहले एकत्र करने के लिए अनुमानित यात्रा समय पर्याप्त नहीं है।",
        "mr": "शेवटच्या वापर वेळेपूर्वी जमा करण्यासाठी अंदाजित प्रवास वेळ पुरेशी नाही.",
    },
    "Image could not be compressed below 500 KB. Try a smaller image.": {
        "hi": "छवि 500 KB से कम करने के लिए संपीड़ित नहीं हो सकी। छोटी छवि आज़माएँ।",
        "mr": "प्रतिमा 500 KB पेक्षा कमी करण्यासाठी संकुचित करता आली नाही. लहान प्रतिमा वापरून पहा.",
    },
    "Image is too large. Upload a file up to 10 MB.": {
        "hi": "छवि बहुत बड़ी है। 10 MB तक की फ़ाइल अपलोड करें।",
        "mr": "प्रतिमा खूप मोठी आहे. 10 MB पर्यंतची फाइल अपलोड करा.",
    },
    "Image must be JPEG, PNG or WebP.": {
        "hi": "छवि JPEG, PNG या WebP होनी चाहिए।",
        "mr": "प्रतिमा JPEG, PNG किंवा WebP असणे आवश्यक आहे.",
    },
    "Image upload is not available right now.": {
        "hi": "छवि अपलोड अभी उपलब्ध नहीं है।",
        "mr": "प्रतिमा अपलोड सध्या उपलब्ध नाही.",
    },
    "Invalid email or password.": {
        "hi": "अमान्य ईमेल या पासवर्ड।",
        "mr": "अवैध ईमेल किंवा पासवर्ड.",
    },
    "Last consumption time must be after the preparation time.": {
        "hi": "अंतिम उपभोग समय तैयारी के समय के बाद होना चाहिए।",
        "mr": "शेवटची वापर वेळ तयारीच्या वेळेनंतर असणे आवश्यक आहे.",
    },
    "Last consumption time must still be in the future for an open donation.": {
        "hi": "खुले दान के लिए अंतिम उपभोग समय भविष्य में होना चाहिए।",
        "mr": "खुल्या देणगीसाठी शेवटची वापर वेळ भविष्यात असणे आवश्यक आहे.",
    },
    "Latitude must be between -90 and 90.": {
        "hi": "अक्षांश -90 और 90 के बीच होना चाहिए।",
        "mr": "अक्षांश -90 आणि 90 दरम्यान असणे आवश्यक आहे.",
    },
    "Limit must be a whole number between 1 and {max_limit}.": {
        "hi": "सीमा 1 से {max_limit} के बीच पूर्णांक होनी चाहिए।",
        "mr": "मर्यादा 1 ते {max_limit} दरम्यान पूर्णांक असणे आवश्यक आहे.",
    },
    "Longitude must be between -180 and 180.": {
        "hi": "देशांतर -180 और 180 के बीच होना चाहिए।",
        "mr": "रेखांश -180 आणि 180 दरम्यान असणे आवश्यक आहे.",
    },
    "Maximum distance must be a number greater than zero.": {
        "hi": "अधिकतम दूरी शून्य से अधिक संख्या होनी चाहिए।",
        "mr": "कमाल अंतर शून्यापेक्षा जास्त संख्या असणे आवश्यक आहे.",
    },
    "NGO is {distance:.1f} km away, beyond the service area of {area:g} km.": {
        "hi": "NGO {distance:.1f} किमी दूर है, जो {area:g} किमी सेवा क्षेत्र से बाहर है।",
        "mr": "NGO {distance:.1f} किमी अंतरावर आहे, जे {area:g} किमी सेवा क्षेत्राच्या बाहेर आहे.",
    },
    "NGO not found.": {"hi": "NGO नहीं मिला।", "mr": "NGO सापडले नाही."},
    "NGO profile not found.": {
        "hi": "NGO प्रोफ़ाइल नहीं मिली।",
        "mr": "NGO प्रोफाइल सापडले नाही.",
    },
    "Only active NGOs can view allocation pickups.": {
        "hi": "केवल सक्रिय NGOs आवंटन पिकअप देख सकते हैं।",
        "mr": "फक्त सक्रिय NGO वाटप पिकअप पाहू शकतात.",
    },
    "Only active donors can view NGO map data.": {
        "hi": "केवल सक्रिय दानदाता NGO मानचित्र डेटा देख सकते हैं।",
        "mr": "फक्त सक्रिय देणगीदार NGO नकाशा डेटा पाहू शकतात.",
    },
    "Only an active NGO account can manage allocations.": {
        "hi": "केवल सक्रिय NGO खाता आवंटन प्रबंधित कर सकता है।",
        "mr": "फक्त सक्रिय NGO खाते वाटप व्यवस्थापित करू शकते.",
    },
    "Only an active NGO account can update its profile.": {
        "hi": "केवल सक्रिय NGO खाता अपनी प्रोफ़ाइल अपडेट कर सकता है।",
        "mr": "फक्त सक्रिय NGO खाते आपले प्रोफाइल अद्यतनित करू शकते.",
    },
    "Only an active NGO account can view matching donations.": {
        "hi": "केवल सक्रिय NGO खाता मिलान वाले दान देख सकता है।",
        "mr": "फक्त सक्रिय NGO खाते जुळणाऱ्या देणग्या पाहू शकते.",
    },
    "Only an active administrator can perform this action.": {
        "hi": "केवल सक्रिय प्रशासक यह कार्य कर सकता है।",
        "mr": "फक्त सक्रिय प्रशासक ही कृती करू शकतो.",
    },
    "Only an active donor account can manage donations.": {
        "hi": "केवल सक्रिय दानदाता खाता दान प्रबंधित कर सकता है।",
        "mr": "फक्त सक्रिय देणगीदार खाते देणग्या व्यवस्थापित करू शकते.",
    },
    "Only an active donor account can view matching donations.": {
        "hi": "केवल सक्रिय दानदाता खाता मिलान वाले दान देख सकता है।",
        "mr": "फक्त सक्रिय देणगीदार खाते जुळणाऱ्या देणग्या पाहू शकते.",
    },
    "Only the donation's donor or an active administrator can view matching NGOs.": {
        "hi": "केवल दान के दानदाता या सक्रिय प्रशासक मिलान वाले NGOs देख सकते हैं।",
        "mr": "फक्त देणगीचा देणगीदार किंवा सक्रिय प्रशासक जुळणारे NGO पाहू शकतात.",
    },
    "Only {available} {unit} remaining for this donation.": {
        "hi": "इस दान के लिए केवल {available} {unit} शेष हैं।",
        "mr": "या देणगीसाठी फक्त {available} {unit} शिल्लक आहेत.",
    },
    "Organization name must be 1 to 200 characters.": {
        "hi": "संगठन का नाम 1 से 200 अक्षरों का होना चाहिए।",
        "mr": "संस्थेचे नाव 1 ते 200 अक्षरांचे असणे आवश्यक आहे.",
    },
    "Password is too long. Use {max_bytes} bytes or fewer.": {
        "hi": "पासवर्ड बहुत लंबा है। {max_bytes} बाइट या कम का उपयोग करें।",
        "mr": "पासवर्ड खूप लांब आहे. {max_bytes} बाइट किंवा कमी वापरा.",
    },
    "Password must be at least {min_length} characters long.": {
        "hi": "पासवर्ड कम से कम {min_length} अक्षरों का होना चाहिए।",
        "mr": "पासवर्ड किमान {min_length} अक्षरांचा असणे आवश्यक आहे.",
    },
    "Password must contain at least one letter and one number.": {
        "hi": "पासवर्ड में कम से कम एक अक्षर और एक अंक होना चाहिए।",
        "mr": "पासवर्डमध्ये किमान एक अक्षर आणि एक अंक असणे आवश्यक आहे.",
    },
    "Pickup date and time is required.": {
        "hi": "पिकअप की तारीख और समय आवश्यक है।",
        "mr": "पिकअपची तारीख आणि वेळ आवश्यक आहे.",
    },
    "Pickup date and time must be a valid date and time.": {
        "hi": "पिकअप की तारीख और समय मान्य होना चाहिए।",
        "mr": "पिकअपची तारीख आणि वेळ वैध असणे आवश्यक आहे.",
    },
    "Pickup latitude is required.": {
        "hi": "पिकअप अक्षांश आवश्यक है।",
        "mr": "पिकअप अक्षांश आवश्यक आहे.",
    },
    "Pickup longitude is required.": {
        "hi": "पिकअप देशांतर आवश्यक है।",
        "mr": "पिकअप रेखांश आवश्यक आहे.",
    },
    "Pickup must be scheduled before the donation's last consumption time.": {
        "hi": "पिकअप दान के अंतिम उपभोग समय से पहले शेड्यूल होना चाहिए।",
        "mr": "पिकअप देणगीच्या शेवटच्या वापर वेळेपूर्वी नियोजित असणे आवश्यक आहे.",
    },
    "Pickup time must be in the future.": {
        "hi": "पिकअप समय भविष्य में होना चाहिए।",
        "mr": "पिकअप वेळ भविष्यात असणे आवश्यक आहे.",
    },
    "Preparation time cannot be in the future. Enter when the food was prepared.": {
        "hi": "तैयारी का समय भविष्य में नहीं हो सकता। भोजन कब तैयार हुआ था वह दर्ज करें।",
        "mr": "तयारीची वेळ भविष्यात असू शकत नाही. अन्न कधी तयार केले त्याची वेळ प्रविष्ट करा.",
    },
    "Priority: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + 0.20 x 0.0 (capacity unavailable) = {total:.1f} of 100.": {
        "hi": "प्राथमिकता: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + 0.20 x 0.0 (क्षमता उपलब्ध नहीं) = {total:.1f} / 100।",
        "mr": "प्राधान्य: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + 0.20 x 0.0 (क्षमता उपलब्ध नाही) = {total:.1f} / 100.",
    },
    "Priority: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + 0.20 x {capacity:.1f} = {total:.1f} of 100.": {
        "hi": "प्राथमिकता: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + 0.20 x {capacity:.1f} = {total:.1f} / 100।",
        "mr": "प्राधान्य: 0.40 x {distance:.1f} + 0.40 x {urgency:.1f} + 0.20 x {capacity:.1f} = {total:.1f} / 100.",
    },
    "Quantity cannot be less than the quantity already allocated ({allocated}).": {
        "hi": "मात्रा पहले से आवंटित मात्रा ({allocated}) से कम नहीं हो सकती।",
        "mr": "प्रमाण आधीच वाटप केलेल्या प्रमाणापेक्षा ({allocated}) कमी असू शकत नाही.",
    },
    "Radius cannot be negative.": {
        "hi": "त्रिज्या ऋणात्मक नहीं हो सकती।",
        "mr": "त्रिज्या ऋणात्मक असू शकत नाही.",
    },
    "Recipient user not found.": {
        "hi": "प्राप्तकर्ता उपयोगकर्ता नहीं मिला।",
        "mr": "प्राप्तकर्ता वापरकर्ता सापडला नाही.",
    },
    "Rejection reason must be 500 characters or fewer.": {
        "hi": "अस्वीकृति का कारण 500 अक्षरों या कम का होना चाहिए।",
        "mr": "नाकारण्याचे कारण 500 अक्षरे किंवा कमी असणे आवश्यक आहे.",
    },
    "Rejection reason must be at least 3 characters.": {
        "hi": "अस्वीकृति का कारण कम से कम 3 अक्षरों का होना चाहिए।",
        "mr": "नाकारण्याचे कारण किमान 3 अक्षरांचे असणे आवश्यक आहे.",
    },
    "Select a valid allocation status filter.": {
        "hi": "मान्य आवंटन स्थिति फ़िल्टर चुनें।",
        "mr": "वैध वाटप स्थिती फिल्टर निवडा.",
    },
    "Select a valid donation category filter.": {
        "hi": "मान्य दान श्रेणी फ़िल्टर चुनें।",
        "mr": "वैध देणगी श्रेणी फिल्टर निवडा.",
    },
    "Select a valid donation status filter.": {
        "hi": "मान्य दान स्थिति फ़िल्टर चुनें।",
        "mr": "वैध देणगी स्थिती फिल्टर निवडा.",
    },
    "Select a valid donor type.": {
        "hi": "मान्य दानदाता प्रकार चुनें।",
        "mr": "वैध देणगीदार प्रकार निवडा.",
    },
    "Select a valid food category filter.": {
        "hi": "मान्य भोजन श्रेणी फ़िल्टर चुनें।",
        "mr": "वैध अन्न श्रेणी फिल्टर निवडा.",
    },
    "Select a valid food category.": {
        "hi": "मान्य भोजन श्रेणी चुनें।",
        "mr": "वैध अन्न श्रेणी निवडा.",
    },
    "Select a valid food type filter.": {
        "hi": "मान्य भोजन प्रकार फ़िल्टर चुनें।",
        "mr": "वैध अन्न प्रकार फिल्टर निवडा.",
    },
    "Select a valid role filter.": {
        "hi": "मान्य भूमिका फ़िल्टर चुनें।",
        "mr": "वैध भूमिका फिल्टर निवडा.",
    },
    "Select a valid unit.": {
        "hi": "मान्य इकाई चुनें।",
        "mr": "वैध एकक निवडा.",
    },
    "Select a valid verification status.": {
        "hi": "मान्य सत्यापन स्थिति चुनें।",
        "mr": "वैध पडताळणी स्थिती निवडा.",
    },
    "Select vegetarian or non-vegetarian.": {
        "hi": "शाकाहारी या मांसाहारी चुनें।",
        "mr": "शाकाहारी किंवा मांसाहारी निवडा.",
    },
    "Service area must be between 1 and 200 km.": {
        "hi": "सेवा क्षेत्र 1 से 200 किमी के बीच होना चाहिए।",
        "mr": "सेवा क्षेत्र 1 ते 200 किमी दरम्यान असणे आवश्यक आहे.",
    },
    "Service area must be greater than zero.": {
        "hi": "सेवा क्षेत्र शून्य से अधिक होना चाहिए।",
        "mr": "सेवा क्षेत्र शून्यापेक्षा जास्त असणे आवश्यक आहे.",
    },
    "The allocation could not be created.": {
        "hi": "आवंटन नहीं बनाया जा सका।",
        "mr": "वाटप तयार करता आले नाही.",
    },
    "The uploaded file is not a valid JPEG, PNG or WebP image.": {
        "hi": "अपलोड की गई फ़ाइल मान्य JPEG, PNG या WebP छवि नहीं है।",
        "mr": "अपलोड केलेली फाइल वैध JPEG, PNG किंवा WebP प्रतिमा नाही.",
    },
    "The uploaded image file is empty.": {
        "hi": "अपलोड की गई छवि फ़ाइल खाली है।",
        "mr": "अपलोड केलेली प्रतिमा फाइल रिकामी आहे.",
    },
    "The uploaded image is not valid.": {
        "hi": "अपलोड की गई छवि मान्य नहीं है।",
        "mr": "अपलोड केलेली प्रतिमा वैध नाही.",
    },
    "This NGO is already verified.": {
        "hi": "यह NGO पहले से सत्यापित है।",
        "mr": "हे NGO आधीच पडताळणी झालेले आहे.",
    },
    "This account is inactive. Contact a FoodBridge administrator.": {
        "hi": "यह खाता निष्क्रिय है। FoodBridge प्रशासक से संपर्क करें।",
        "mr": "हे खाते निष्क्रिय आहे. FoodBridge प्रशासकाशी संपर्क करा.",
    },
    "This account is not active.": {
        "hi": "यह खाता सक्रिय नहीं है।",
        "mr": "हे खाते सक्रिय नाही.",
    },
    "This allocation is {status} and cannot be cancelled.": {
        "hi": "यह आवंटन {status} है और रद्द नहीं किया जा सकता।",
        "mr": "हे वाटप {status} आहे आणि रद्द करता येत नाही.",
    },
    "This allocation is {status} and cannot be marked collected.": {
        "hi": "यह आवंटन {status} है और इसे एकत्र किया हुआ चिह्नित नहीं किया जा सकता।",
        "mr": "हे वाटप {status} आहे आणि ते जमा झाले असे चिन्हांकित करता येत नाही.",
    },
    "This allocation is {status} and cannot be marked distributed.": {
        "hi": "यह आवंटन {status} है और इसे वितरित चिह्नित नहीं किया जा सकता।",
        "mr": "हे वाटप {status} आहे आणि ते वितरित असे चिन्हांकित करता येत नाही.",
    },
    "This allocation is {status} and cannot be scheduled.": {
        "hi": "यह आवंटन {status} है और शेड्यूल नहीं किया जा सकता।",
        "mr": "हे वाटप {status} आहे आणि नियोजित करता येत नाही.",
    },
    "This donation can no longer be edited.": {
        "hi": "यह दान अब संपादित नहीं किया जा सकता।",
        "mr": "ही देणगी आता संपादित करता येत नाही.",
    },
    "This donation has food that was already collected or distributed and cannot be changed.": {
        "hi": "इस दान में से भोजन पहले ही एकत्र या वितरित किया जा चुका है, इसलिए इसे बदला नहीं जा सकता।",
        "mr": "या देणगीतील अन्न आधीच जमा किंवा वाटप केलेले आहे, म्हणून ते बदलता येत नाही.",
    },
    "This donation has passed its last consumption time and cannot be cancelled.": {
        "hi": "इस दान की अंतिम उपभोग समय सीमा बीत चुकी है, इसलिए इसे रद्द नहीं किया जा सकता।",
        "mr": "या देणगीची शेवटची वापर वेळ उलटली आहे, म्हणून ती रद्द करता येत नाही.",
    },
    "This donation has passed its last consumption time and cannot be edited.": {
        "hi": "इस दान की अंतिम उपभोग समय सीमा बीत चुकी है, इसलिए इसे संपादित नहीं किया जा सकता।",
        "mr": "या देणगीची शेवटची वापर वेळ उलटली आहे, म्हणून ती संपादित करता येत नाही.",
    },
    "This donation has passed its last consumption time.": {
        "hi": "इस दान की अंतिम उपभोग समय सीमा बीत चुकी है।",
        "mr": "या देणगीची शेवटची वापर वेळ उलटली आहे.",
    },
    "This donation is no longer available for allocation.": {
        "hi": "यह दान अब आवंटन के लिए उपलब्ध नहीं है।",
        "mr": "ही देणगी आता वाटपासाठी उपलब्ध नाही.",
    },
    "This donation is {distance:.1f} km away, beyond your service area of {area} km.": {
        "hi": "यह दान {distance:.1f} किमी दूर है, जो आपके {area} किमी सेवा क्षेत्र से बाहर है।",
        "mr": "ही देणगी {distance:.1f} किमी अंतरावर आहे, जी तुमच्या {area} किमी सेवा क्षेत्राच्या बाहेर आहे.",
    },
    "This donation is {status} and can no longer be edited.": {
        "hi": "यह दान {status} है और अब संपादित नहीं किया जा सकता।",
        "mr": "ही देणगी {status} आहे आणि आता संपादित करता येत नाही.",
    },
    "This donation is {status} and cannot be cancelled.": {
        "hi": "यह दान {status} है और रद्द नहीं किया जा सकता।",
        "mr": "ही देणगी {status} आहे आणि रद्द करता येत नाही.",
    },
    "This donation no longer has enough remaining quantity.": {
        "hi": "इस दान में अब इतनी शेष मात्रा नहीं बची है।",
        "mr": "या देणगीत आता पुरेसे शिल्लक प्रमाण नाही.",
    },
    "This exceeds your remaining daily capacity of {remaining} {unit}.": {
        "hi": "यह आपकी शेष दैनिक क्षमता {remaining} {unit} से अधिक है।",
        "mr": "हे तुमच्या {remaining} {unit} या शिल्लक दैनिक क्षमतेपेक्षा जास्त आहे.",
    },
    "This user is not an NGO.": {
        "hi": "यह उपयोगकर्ता NGO नहीं है।",
        "mr": "हा वापरकर्ता NGO नाही.",
    },
    "Urgency window must be greater than zero.": {
        "hi": "तात्कालिकता विंडो शून्य से अधिक होनी चाहिए।",
        "mr": "तातडीचा कालावधी शून्यापेक्षा जास्त असणे आवश्यक आहे.",
    },
    "Urgency: {hours:.1f} hours left before last consumption time; {urgency:.1f} of 100 on a {window:g}-hour window.": {
        "hi": "तात्कालिकता: अंतिम उपभोग समय से पहले {hours:.1f} घंटे शेष; {window:g} घंटे की विंडो में {urgency:.1f} / 100।",
        "mr": "तातडी: शेवटच्या वापर वेळेपूर्वी {hours:.1f} तास शिल्लक; {window:g} तासांच्या कालावधीत {urgency:.1f} / 100.",
    },
    "User not found.": {"hi": "उपयोगकर्ता नहीं मिला।", "mr": "वापरकर्ता सापडला नाही."},
    "You cannot deactivate your own account.": {
        "hi": "आप अपना खाता निष्क्रिय नहीं कर सकते।",
        "mr": "तुम्ही तुमचे खाते निष्क्रिय करू शकत नाही.",
    },
    "Your NGO already has an active claim on this donation.": {
        "hi": "आपके NGO का इस दान पर पहले से सक्रिय दावा है।",
        "mr": "तुमच्या NGO चा या देणगीवर आधीच सक्रिय दावा आहे.",
    },
    "Your NGO has no remaining daily capacity.": {
        "hi": "आपके NGO की कोई शेष दैनिक क्षमता नहीं है।",
        "mr": "तुमच्या NGO कडे शिल्लक दैनिक क्षमता नाही.",
    },
    "Your NGO is not currently accepting donations.": {
        "hi": "आपका NGO अभी दान स्वीकार नहीं कर रहा है।",
        "mr": "तुमचे NGO सध्या देणग्या स्वीकारत नाही.",
    },
    "Your NGO must be verified before you can accept donations.": {
        "hi": "दान स्वीकार करने से पहले आपके NGO का सत्यापन होना चाहिए।",
        "mr": "देणग्या स्वीकारण्यापूर्वी तुमच्या NGO ची पडताळणी झालेली असणे आवश्यक आहे.",
    },
    "Your NGO must be verified before you can view matching donations.": {
        "hi": "मिलान वाले दान देखने से पहले आपके NGO का सत्यापन होना चाहिए।",
        "mr": "जुळणाऱ्या देणग्या पाहण्यापूर्वी तुमच्या NGO ची पडताळणी झालेली असणे आवश्यक आहे.",
    },
    "allocation_id must be a positive integer.": {
        "hi": "allocation_id एक धनात्मक पूर्णांक होना चाहिए।",
        "mr": "allocation_id धन पूर्णांक असणे आवश्यक आहे.",
    },
    "donation_id must be a positive integer.": {
        "hi": "donation_id एक धनात्मक पूर्णांक होना चाहिए।",
        "mr": "donation_id धन पूर्णांक असणे आवश्यक आहे.",
    },
    "limit must be a positive integer.": {
        "hi": "limit एक धनात्मक पूर्णांक होना चाहिए।",
        "mr": "limit धन पूर्णांक असणे आवश्यक आहे.",
    },
    "message is required.": {"hi": "संदेश आवश्यक है।", "mr": "संदेश आवश्यक आहे."},
    "message must be 1000 characters or fewer.": {
        "hi": "संदेश 1000 अक्षरों या कम का होना चाहिए।",
        "mr": "संदेश 1000 अक्षरे किंवा कमी असणे आवश्यक आहे.",
    },
    "notification_id must be a positive integer.": {
        "hi": "notification_id एक धनात्मक पूर्णांक होना चाहिए।",
        "mr": "notification_id धन पूर्णांक असणे आवश्यक आहे.",
    },
    "notification_type must be one of {types}": {
        "hi": "notification_type इनमें से एक होना चाहिए: {types}",
        "mr": "notification_type यापैकी एक असणे आवश्यक आहे: {types}",
    },
    "title is required.": {"hi": "शीर्षक आवश्यक है।", "mr": "शीर्षक आवश्यक आहे."},
    "title must be 200 characters or fewer.": {
        "hi": "शीर्षक 200 अक्षरों या कम का होना चाहिए।",
        "mr": "शीर्षक 200 अक्षरे किंवा कमी असणे आवश्यक आहे.",
    },
    "user_id must be a positive integer.": {
        "hi": "user_id एक धनात्मक पूर्णांक होना चाहिए।",
        "mr": "user_id धन पूर्णांक असणे आवश्यक आहे.",
    },
    "{field} is required and must be a number.": {
        "hi": "{field} आवश्यक है और एक संख्या होनी चाहिए।",
        "mr": "{field} आवश्यक आहे आणि संख्या असणे आवश्यक आहे.",
    },
    "{field} is required.": {"hi": "{field} आवश्यक है।", "mr": "{field} आवश्यक आहे."},
    "{field} must be a finite number.": {
        "hi": "{field} एक परिमित संख्या होनी चाहिए।",
        "mr": "{field} मर्यादित संख्या असणे आवश्यक आहे.",
    },
    "{field} must be a number.": {
        "hi": "{field} एक संख्या होनी चाहिए।",
        "mr": "{field} संख्या असणे आवश्यक आहे.",
    },
    "{field} must be a valid date and time.": {
        "hi": "{field} एक मान्य दिनांक और समय होना चाहिए।",
        "mr": "{field} वैध तारीख आणि वेळ असणे आवश्यक आहे.",
    },
    "{field} must be at least {min_len} characters long.": {
        "hi": "{field} कम से कम {min_len} अक्षरों का होना चाहिए।",
        "mr": "{field} किमान {min_len} अक्षरांचे असणे आवश्यक आहे.",
    },
    "{field} must be at least {minimum}.": {
        "hi": "{field} कम से कम {minimum} होना चाहिए।",
        "mr": "{field} किमान {minimum} असणे आवश्यक आहे.",
    },
    "{field} must be between 0 and 100.": {
        "hi": "{field} 0 और 100 के बीच होना चाहिए।",
        "mr": "{field} 0 आणि 100 दरम्यान असणे आवश्यक आहे.",
    },
    "{field} must be between {low:g} and {high:g}.": {
        "hi": "{field} {low:g} और {high:g} के बीच होना चाहिए।",
        "mr": "{field} {low:g} आणि {high:g} दरम्यान असणे आवश्यक आहे.",
    },
    "{field} must be greater than zero.": {
        "hi": "{field} शून्य से अधिक होना चाहिए।",
        "mr": "{field} शून्यापेक्षा मोठे असणे आवश्यक आहे.",
    },
    "{field} must be {max_len} characters or fewer.": {
        "hi": "{field} {max_len} अक्षरों या कम का होना चाहिए।",
        "mr": "{field} {max_len} अक्षरे किंवा कमी असणे आवश्यक आहे.",
    },
    "{field} must be {maximum} or less.": {
        "hi": "{field} {maximum} या उससे कम होना चाहिए।",
        "mr": "{field} {maximum} किंवा त्यापेक्षा कमी असणे आवश्यक आहे.",
    },
    "Estimated meal portions": {
        "hi": "अनुमानित भोजन भाग",
        "mr": "अंदाजित जेवणाचे भाग",
    },
    "Accept and collect food.": {
        "hi": "दान स्वीकार करें और ले जाएँ।",
        "mr": "देणगी स्वीकार करा आणि ने जा.",
    },
    "Access your FoodBridge account": {
        "hi": "अपना FoodBridge खाता एक्सेस करें",
        "mr": "तुमचे FoodBridge खाते ऍक्सेस करा",
    },
    "Accurate food descriptions and quantities": {
        "hi": "सटीक भोजन विवरण और मात्रा",
        "mr": "अचूक अन्न विवरण आणि प्रमाण",
    },
    "Admin log in": {
        "hi": "प्रशासक लॉग इन",
        "mr": "प्रशासक लॉग इन",
    },
    "Administrator account created for {email}.": {
        "hi": "{email} के लिए प्रशासक खाता बनाया गया।",
        "mr": "{email} साठी प्रशासक खाते तयार केले.",
    },
    "Administrator login": {
        "hi": "प्रशासक लॉगिन",
        "mr": "प्रशासक लॉगिन",
    },
    "Administrators": {
        "hi": "प्रशासक",
        "mr": "प्रशासक",
    },
    "An NGO can accept part of a donation when it cannot take the full quantity.": {
        "hi": "NGO पूरी मात्रा न ले पाने पर दान का एक भाग स्वीकार कर सकता है।",
        "mr": "NGO संपूर्ण प्रमाण न घेऊ शकल्यास देणगीचा भाग स्वीकारू शकतो.",
    },
    "Be Part of the Solution. Share Food, Spread Hope.": {
        "hi": "समाधान का हिस्सा बनें। भोजन साझा करें, आशा फैलाएँ।",
        "mr": "उपायाचा भाग व्हा. अन्न शेअर करा, आशा पसरवा.",
    },
    "Choose an option": {
        "hi": "एक विकल्प चुनें",
        "mr": "एक पर्याय निवडा",
    },
    "Clear details about food type, quantity and preparation time help NGOs decide if they can accept.": {
        "hi": "भोजन प्रकार, मात्रा और तैयारी समय का स्पष्ट विवरण NGOs को स्वीकार करने का निर्णय लेने में मदद करता है।",
        "mr": "अन्न प्रकार, प्रमाण आणि तयारीची वेळ याचे स्पष्ट तपशील NGO ला स्वीकार करण्याचा निर्णय घेण्यास मदत करतात.",
    },
    "Clear information helps every pickup go safely.": {
        "hi": "स्पष्ट जानकारी हर पिकअप को सुरक्षित बनाती है।",
        "mr": "स्पष्ट माहिती प्रत्येक पिकअप सुरक्षित करते.",
    },
    "Close menu": {
        "hi": "मेनू बंद करें",
        "mr": "मेनू बंद करा",
    },
    "Community": {
        "hi": "समुदाय",
        "mr": "समुदाय",
    },
    "Complete verification.": {
        "hi": "सत्यापन पूरा करें।",
        "mr": "पडताळणी पूर्ण करा.",
    },
    "Completed Donations": {
        "hi": "पूर्ण दान",
        "mr": "पूर्ण देणग्या",
    },
    "Confirm allocation and pickup.": {
        "hi": "आवंटन और पिकअप की पुष्टि करें।",
        "mr": "वाटप आणि पिकअप निश्चित करा.",
    },
    "Connect donors with suitable NGOs": {
        "hi": "दानदाताओं को उपयुक्त NGOs से जोड़ें",
        "mr": "देणगीदारांना योग्य NGO सोबत जोडा",
    },
    "Consumption deadlines": {
        "hi": "उपभोग समय सीमा",
        "mr": "वापर अंतिम मुदत",
    },
    "Create a new administrator": {
        "hi": "नया प्रशासक बनाएँ",
        "mr": "नवीन प्रशासक तयार करा",
    },
    "Create administrator account": {
        "hi": "प्रशासक खाता बनाएँ",
        "mr": "प्रशासक खाते तयार करा",
    },
    "Discover suitable donations.": {
        "hi": "उपयुक्त दान खोजें।",
        "mr": "पात्र देणग्या शोधा.",
    },
    "Donate Surplus Food": {
        "hi": "अतिरिक्त भोजन दान करें",
        "mr": "अतिरिक्त अन्न दान करा",
    },
    "Donors and NGOs see pickup details, contact information and status updates in one place.": {
        "hi": "दानदाता और NGO पिकअप विवरण, संपर्क जानकारी और स्थिति अपडेट एक ही जगह देखते हैं।",
        "mr": "देणगीदार आणि NGO पिकअप तपशील, संपर्क माहिती आणि स्थिती अपडेट एकाच ठिकाणी पाहतात.",
    },
    "Donors describe how the food was stored and handled so NGOs can check it before collection.": {
        "hi": "दानदाता बताते हैं कि भोजन कैसे संग्रहीत और संभाला गया, ताकि NGO लेने से पहले जाँच कर सकें।",
        "mr": "देणगीदार अन्न कसे साठवले आणि हाताळले ते सांगतात, जेणेकरून NGO घेण्यापूर्वी तपासू शकतात.",
    },
    "Each donation shows a last consumption time, so NGOs can plan a safe pickup and distribution.": {
        "hi": "हर दान में अंतिम उपभोग समय दिखता है, ताकि NGO सुरक्षित पिकअप और वितरण की योजना बना सकें।",
        "mr": "प्रत्येक देणगीत शेवटची वापर वेळ दिसते, जेणेकरून NGO सुरक्षित पिकअप आणि वाटप नियोजन करू शकतात.",
    },
    "Existing User Login": {
        "hi": "मौजूदा उपयोगकर्ता लॉगिन",
        "mr": "विद्यमान वापरकर्ता लॉगिन",
    },
    "Existing donor and NGO accounts log in with the email and password used at registration.": {
        "hi": "मौजूदा दानदाता और NGO खाते पंजीकरण में उपयोग किए गए ईमेल और पासवर्ड से लॉग इन करते हैं।",
        "mr": "विद्यमान देणगीदार आणि NGO खाते नोंदणीत वापरलेल्या ईमेल आणि पासवर्डने लॉग इन करतात.",
    },
    "Food Safety and Trust": {
        "hi": "भोजन सुरक्षा और विश्वास",
        "mr": "अन्न सुरक्षा आणि विश्वास",
    },
    "Food quality and safe handling": {
        "hi": "भोजन गुणवत्ता और सुरक्षित हैंडलिंग",
        "mr": "अन्न गुणवत्ता आणि सुरक्षित हाताळणी",
    },
    "FoodBridge brings donors and verified NGOs together in one shared space.": {
        "hi": "FoodBridge दानदाताओं और सत्यापित NGOs को एक साझा स्थान पर लाता है।",
        "mr": "FoodBridge देणगीदार आणि पडताळणी झालेले NGO एका साझा जागेत आणते.",
    },
    "FoodBridge connects food donors with verified NGOs to redistribute surplus edible food, reduce food waste and support communities.": {
        "hi": "FoodBridge भोजन दानदाताओं को सत्यापित NGOs से जोड़कर अतिरिक्त खाद्य भोजन का पुनर्वितरण करता है, भोजन बर्बादी कम करता है और समुदायों की मदद करता है।",
        "mr": "FoodBridge अन्न देणगीदारांना पडताळणी झालेल्या NGO सोबत जोडून अतिरिक्त खाद्य अन्नाचे पुनर्वाटप करते, अन्नाची वायफळ बर्बादी कमी करते आणि समुदायांना मदत करते.",
    },
    "For Donors": {
        "hi": "दानदाताओं के लिए",
        "mr": "देणगीदारांसाठी",
    },
    "For NGOs": {
        "hi": "NGOs के लिए",
        "mr": "NGO साठी",
    },
    "Fresh produce": {
        "hi": "ताज़ा उपज",
        "mr": "ताजे उत्पादन",
    },
    "Get suitable NGO matches.": {
        "hi": "उपयुक्त NGO मिलान पाएँ।",
        "mr": "पात्र NGO जुळवणी मिळवा.",
    },
    "Give surplus edible food a second purpose instead of sending it to waste.": {
        "hi": "बर्बादी में जाने के बजाय अतिरिक्त खाद्य भोजन को दूसरा उपयोग दें।",
        "mr": "वाया जाण्याऐवजी अतिरिक्त खाद्य अन्नाला दुसरा उपयोग द्या.",
    },
    "How FoodBridge Works": {
        "hi": "FoodBridge कैसे काम करता है",
        "mr": "FoodBridge कसे कार्य करते",
    },
    "In-app notifications keep donors and NGOs informed about requests, approvals and pickups.": {
        "hi": "ऐप की सूचनाएँ दानदाताओं और NGOs को अनुरोध, अनुमोदन और पिकअप के बारे में अवगत रखती हैं।",
        "mr": "अॅपमधील सूचना देणगीदार आणि NGO ला विनंती, मंजुरी आणि पिकअपबाबत माहिती देतात.",
    },
    "Join as an NGO": {
        "hi": "NGO के रूप में जुड़ें",
        "mr": "NGO म्हणून जोडा",
    },
    "Less waste": {
        "hi": "कम बर्बादी",
        "mr": "कमी वायफळ",
    },
    "List your surplus food.": {
        "hi": "अपना अतिरिक्त भोजन सूचीबद्ध करें।",
        "mr": "तुमचे अतिरिक्त अन्न सूचीबद्ध करा.",
    },
    "Live figures from FoodBridge.": {
        "hi": "FoodBridge से लाइव आँकड़े।",
        "mr": "FoodBridge चे थेट आकडे.",
    },
    "Location-based matching": {
        "hi": "स्थान-आधारित मिलान",
        "mr": "स्थान-आधारित जुळवणी",
    },
    "Log in as": {
        "hi": "लॉग इन रूप",
        "mr": "लॉग इन रूप",
    },
    "Login or Register": {
        "hi": "लॉगिन या रजिस्टर",
        "mr": "लॉगिन किंवा नोंदणी",
    },
    "Meals": {
        "hi": "भोजन",
        "mr": "जेवण",
    },
    "Multilingual accessibility": {
        "hi": "बहुभाषी पहुँच",
        "mr": "बहुभाषिक उपलब्धता",
    },
    "Navigation menu": {
        "hi": "नेविगेशन मेनू",
        "mr": "नेव्हिगेशन मेनू",
    },
    "Notifications and pickup coordination": {
        "hi": "सूचनाएँ और पिकअप समन्वय",
        "mr": "सूचना आणि पिकअप समन्वय",
    },
    "Only NGOs approved by a FoodBridge administrator can accept and collect donations.": {
        "hi": "केवल FoodBridge प्रशासक द्वारा अनुमोदित NGOs दान स्वीकार और ले सकते हैं।",
        "mr": "फक्त FoodBridge प्रशासकाने मंजूर केलेले NGO देणग्या स्वीकारू आणि ने जा शकतात.",
    },
    "Only a signed-in administrator can create another administrator account. Public admin registration is not allowed.": {
        "hi": "केवल साइन-इन प्रशासक ही दूसरा प्रशासक खाता बना सकता है। सार्वजनिक एडमिन पंजीकरण अनुमत नहीं है।",
        "mr": "फक्त साइन-इन प्रशासकच दुसरे प्रशासक खाते तयार करू शकतो. सार्वजनिक अॅडमिन नोंदणी अनुमत नाही.",
    },
    "Only existing administrators can log in here. New administrator accounts are created by a signed-in administrator from the admin dashboard. Public admin registration is not allowed.": {
        "hi": "केवल मौजूदा प्रशासक यहाँ लॉग इन कर सकते हैं। नए प्रशासक खाते साइन-इन प्रशासक द्वारा एडमिन डैशबोर्ड से बनाए जाते हैं। सार्वजनिक एडमिन पंजीकरण अनुमत नहीं है।",
        "mr": "फक्त विद्यमान प्रशासक येथे लॉग इन करू शकतात. नवीन प्रशासक खाते साइन-इन प्रशासकाने अॅडमिन डॅशबोर्डवरून तयार केले जातात. सार्वजनिक अॅडमिन नोंदणी अनुमत नाही.",
    },
    "Open menu": {
        "hi": "मेनू खोलें",
        "mr": "मेनू उघडा",
    },
    "Our Impact": {
        "hi": "हमारा प्रभाव",
        "mr": "आमचा प्रभाव",
    },
    "Partial food allocation": {
        "hi": "आंशिक भोजन आवंटन",
        "mr": "अंशतः अन्न वाटप",
    },
    "Pickup coordination": {
        "hi": "पिकअप समन्वय",
        "mr": "पिकअप समन्वय",
    },
    "Practical tools for donors and NGOs working to share food.": {
        "hi": "भोजन साझा करने के लिए दानदाताओं और NGOs के लिए व्यावहारिक टूल्स।",
        "mr": "अन्न शेअर करण्यासाठी देणगीदार आणि NGO साठी व्यावहारिक साधने.",
    },
    "Reduce food waste": {
        "hi": "भोजन बर्बादी कम करें",
        "mr": "अन्न वाया बर्बादी कमी करा",
    },
    "Register as Donor": {
        "hi": "दानदाता के रूप में पंजीकरण",
        "mr": "देणगीदार म्हणून नोंदणी",
    },
    "Register your NGO.": {
        "hi": "अपना NGO पंजीकृत करें।",
        "mr": "तुमचा NGO नोंदणी करा.",
    },
    "Register your organization.": {
        "hi": "अपना संगठन पंजीकृत करें।",
        "mr": "तुमची संस्था नोंदणी करा.",
    },
    "Registered Donors": {
        "hi": "पंजीकृत दानदाता",
        "mr": "नोंदणीकृत देणगीदार",
    },
    "Rule-based recommendations rank NGOs by distance, urgency and capacity. Matching is not AI decision making.": {
        "hi": "नियम-आधारित सिफारिशें दूरी, तात्कालिकता और क्षमता के आधार पर NGOs को रैंक करती हैं। मिलान AI निर्णय नहीं है।",
        "mr": "नियम-आधारित शिफारसी अंतर, तातडी आणि क्षमतेनुसार NGO रॅंक करतात. जुळवणी AI निर्णय नाही.",
    },
    "The administrator account could not be created. Please try again.": {
        "hi": "प्रशासक खाता नहीं बना। कृपया फिर प्रयास करें।",
        "mr": "प्रशासक खाते तयार झाले नाही. कृपया पुन्हा प्रयत्न करा.",
    },
    "This account is not an administrator account.": {
        "hi": "यह खाता प्रशासक खाता नहीं है।",
        "mr": "हे खाते प्रशासक खाते नाही.",
    },
    "This account is not registered as {role}.": {
        "hi": "यह खाता {role} के रूप में पंजीकृत नहीं है।",
        "mr": "हे खाते {role} रूपात नोंदणी झालेले नाही.",
    },
    "Total Donations": {
        "hi": "कुल दान",
        "mr": "एकूण देणग्या",
    },
    "Turn Surplus Food Into Meals. Make Every Meal Count.": {
        "hi": "अतिरिक्त भोजन को भोजन में बदलें। हर भोजन मायने रखता है।",
        "mr": "अतिरिक्त अन्न जेवणात रूपांतरित करा. प्रत्येक जेवण महत्त्वाचे आहे.",
    },
    "Two simple workflows connect surplus food with communities.": {
        "hi": "दो सरल वर्कफ़्लो अतिरिक्त भोजन को समुदायों से जोड़ते हैं।",
        "mr": "दोन सोप्या वर्कफ्लो अतिरिक्त अन्न समुदायांशी जोडतात.",
    },
    "Use FoodBridge in English, Hindi or Marathi at any time.": {
        "hi": "किसी भी समय FoodBridge अंग्रेज़ी, हिंदी या मराठी में उपयोग करें।",
        "mr": "कधीही FoodBridge इंग्रजी, हिंदी किंवा मराठीमध्ये वापरा.",
    },
    "Verified NGO participation": {
        "hi": "सत्यापित NGO भागीदारी",
        "mr": "पडताळणी झालेली NGO भागीदारी",
    },
    "Whether you have surplus food or a community to serve, FoodBridge connects you with the right partner.": {
        "hi": "चाहे आपके पास अतिरिक्त भोजन हो या सेवा करने का समुदाय, FoodBridge आपको सही साझेदार से जोड़ता है।",
        "mr": "तुमच्याकडे अतिरिक्त अन्न असो किंवा सेवा करण्यासाठी समुदाय, FoodBridge तुम्हाला योग्य भागीदाराशी जोडते.",
    },
    "Why FoodBridge?": {
        "hi": "FoodBridge क्यों?",
        "mr": "FoodBridge का?",
    },
    "Estimated portions": {"hi": "अनुमानित भाग", "mr": "अंदाजित भाग"},
    "Preparation time": {"hi": "तैयारी का समय", "mr": "तयारीची वेळ"},
    "Contact phone": {"hi": "संपर्क फ़ोन", "mr": "संपर्क फोन"},
    "Average speed": {"hi": "औसत गति", "mr": "सरासरी वेग"},
    "Radius": {"hi": "त्रिज्या", "mr": "त्रिज्या"},
    "Minutes left": {"hi": "शेष मिनट", "mr": "शिल्लक मिनिटे"},
    "Urgency window": {"hi": "तात्कालिकता विंडो", "mr": "तातडीचा कालावधी"},
    "Portions needed": {"hi": "आवश्यक भाग", "mr": "आवश्यक भाग"},
}

def get_language() -> str:
    """Return the selected language code (defaults to English)."""
    try:
        import streamlit as st

        value = st.session_state.get(STATE_KEY, DEFAULT_LANGUAGE)
    except Exception:
        return DEFAULT_LANGUAGE
    return value if value in LANGUAGES else DEFAULT_LANGUAGE


def set_language(code: str) -> None:
    """Set the interface language for this browser session."""
    if code not in LANGUAGES:
        code = DEFAULT_LANGUAGE
    import streamlit as st

    st.session_state[STATE_KEY] = code


def t(text: str, language: str | None = None) -> str:
    """Translate English text into the selected language.

    Unknown keys fall back to the English text, so the UI never breaks when a
    string has no translation yet.
    """
    if not text:
        return text
    lang = language or get_language()
    if lang == DEFAULT_LANGUAGE:
        return text
    return TRANSLATIONS.get(text, {}).get(lang, text)


def tf(text: str, language: str | None = None, **values) -> str:
    """Translate a message template, then fill named placeholders.

    Dynamic values (quantities, distances, dates, names) are inserted after
    translation, so they are never translated. If the translated template has
    a broken placeholder, this falls back to the English template.
    """
    translated = t(text, language)
    try:
        return translated.format(**values)
    except (KeyError, IndexError, ValueError):
        try:
            return text.format(**values)
        except (KeyError, IndexError, ValueError):
            return translated


def render_language_selector():
    """Show the compact language selector in the page header and return the language code."""
    import streamlit as st

    if STATE_KEY not in st.session_state:
        st.session_state[STATE_KEY] = DEFAULT_LANGUAGE

    names = list(LANGUAGES.values())
    current_name = LANGUAGES[get_language()]
    if st.session_state.get(SELECTOR_KEY) not in names:
        st.session_state[SELECTOR_KEY] = current_name

    selected_name = st.selectbox(
        t("Language"),
        options=names,
        format_func=lambda name: f"🌐 {name}",
        key=SELECTOR_KEY,
        label_visibility="collapsed",
    )
    selected_code = next(
        code for code, name in LANGUAGES.items() if name == selected_name
    )
    st.session_state[STATE_KEY] = selected_code
    return selected_code