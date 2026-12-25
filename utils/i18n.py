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


def render_language_selector():
    """Show the language selector in the sidebar and return the language code."""
    import streamlit as st

    if STATE_KEY not in st.session_state:
        st.session_state[STATE_KEY] = DEFAULT_LANGUAGE

    names = list(LANGUAGES.values())
    current_name = LANGUAGES[get_language()]
    if st.session_state.get(SELECTOR_KEY) not in names:
        st.session_state[SELECTOR_KEY] = current_name

    selected_name = st.sidebar.selectbox(
        t("Language"),
        options=names,
        key=SELECTOR_KEY,
    )
    selected_code = next(
        code for code, name in LANGUAGES.items() if name == selected_name
    )
    st.session_state[STATE_KEY] = selected_code
    return selected_code
