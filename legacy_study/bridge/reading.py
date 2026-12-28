# Serial numbers refer to the private hash-ordered review only. One AI reading, no human coding.
# Retain a clear account of trying the focal guidance, including an outcome in a restricted
# setting or after additional steps. Exclude generic appreciation, other people's suggestions,
# unattributed standalone commands, alternate fixes and inconclusive referents. Mixed can count both.
worked={1,13,33,34,38,49,60,88,93,166,172,176,178,184,192,212,226,228,238,283,292,310,314,325,327,335,336,379,382}
difficulty={13,23,30,152,192,194,241,282,292,295,324,327,329,351,358,365,376,383}
narrow=r"""\b(?:(?:work(?:s|ed|ing)?|fail(?:s|ed|ing)?|help(?:s|ed)?|did(?:n't)?(?: do)? (?:the trick|it)|solution|success|error|issue|result|problem|breaks?|broke)\b.{0,30}?\b(?:for (?:me|us)|my (?:case|system|machine|environment|setup)|me\b)|(?:fix(?:es|ed)?|solv(?:e|ed|es)|resolv(?:e|ed|es)|sav(?:e|es|ed)|caus(?:e|ed|es)) (?:me|us|my|our)\b|(?:i|we) (?:could(?:n't| not)|can(?:'t|not)|got|managed|was able|have been able|tried|had to|had no|could|couldn.t) .{0,55}?\b(?:work|error|issue|success|failed|result|fix|solve|exception|problem|luck)\b|(?:for me|in my case)\b.{0,60}?\b(?:work(?:s|ed|ing)?|help(?:ed|s)?|fail(?:s|ed)?|fix(?:ed)?|solv(?:e|ed)|error|problem)\b)"""
