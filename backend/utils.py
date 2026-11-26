"""
TruthLens Backend Utility Helpers and Preset News Samples
"""

SAMPLE_NEWS_ARTICLES = [
    {
        'id': 'fake_sample_1',
        'title': 'Secret Vaccine Microchip Conspiracy',
        'type': 'Fake News (Conspiracy / Tabloid)',
        'text': (
            "SHOCKING BOMBSHELL: Whistleblower leaks secret government memo proving massive underground "
            "conspiracy to inject tracking nano-chips into everyday citizens through mandatory vaccines! "
            "Mainstream media is in absolute panic and completely refusing to air the truth! Watch the explosive "
            "video before it gets completely banned by globalist tech overlords! Share everywhere immediately!!"
        )
    },
    {
        'id': 'fake_sample_2',
        'title': 'Alien Megastructure Discovered in Orbit',
        'type': 'Fake News (Sensational Clickbait)',
        'text': (
            "UNBELIEVABLE: Astronomers terrified after discovering colossal alien mother-ship hidden behind the moon! "
            "Top government scientists were ordered to keep silent about the terrifying extraterrestrial threat. "
            "Insider leaks reveal world leaders are already preparing secret underground bunkers. You will not believe "
            "what they found on the dark side of the lunar surface! Full video leak inside!"
        )
    },
    {
        'id': 'real_sample_1',
        'title': 'Senate Approves Bipartisan Infrastructure Investment Bill',
        'type': 'Real News (Standard Journalistic)',
        'text': (
            "The Senate on Tuesday passed a comprehensive $1.2 trillion bipartisan infrastructure package, "
            "authorizing major federal investments in roads, bridges, public transit, and clean water networks. "
            "The legislation received broad cross-party support, with 19 members of the minority caucus joining "
            "the majority in a 69-30 vote. Officials from the Department of Transportation indicated that implementation "
            "guidelines would be issued following congressional committee reviews next month."
        )
    },
    {
        'id': 'real_sample_2',
        'title': 'Global Central Banks Coordinate Policy Amid Inflation Data',
        'type': 'Real News (Financial Reporting)',
        'text': (
            "Federal Reserve policymakers and European central bankers met on Thursday in Zurich to evaluate "
            "cross-border interest rate trajectories following new quarterly consumer price indices. The Department "
            "of Labor released inflation metrics showing core expenditure cooled to 2.8 percent year-over-year. "
            "Economists noted that stable employment figures and moderate wage growth suggest gradual policy normalization "
            "over the coming quarters."
        )
    }
]


def get_preset_samples():
    return SAMPLE_NEWS_ARTICLES
