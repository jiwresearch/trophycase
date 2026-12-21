"""Which level an award belongs to: the wing's own pro league, another pro league, college, youth or school.

Used by build_hoops.py (a 4th element on each entry of the award table: "college", "youth" or "school"; pro awards carry none)
and by check_awards.py (a pro award dated before the player's first pro season is an error; a college or youth award is not).
The basketball audit counted 488 college and FIBA youth awards as pro awards because nothing in the data said which level an
award was: "ACC Rookie of the Year", "NIT champion", "FIBA Under-19 World Cup MVP" look like pro awards by name alone.
"""
import re

YOUTH = re.compile(r"\bUnder[- ]?\d\d|\bU-?\d\d\b|\bU\d\d\b|\bjunior\b|Next Generation|\bNGT\b|\bCYBL\b|BioSteel|All-Canadian|Hoop Summit|"
                   r"\byouth\b|McDonald's|Jordan Brand|\bAAU\b", re.I)
SCHOOL = re.compile(r"High School|\bIHSAA\b|\bCIF\b|Mr\. Basketball|Miss Basketball|Mr\. Football|Gatorade|\bParade\b|prep\b", re.I)
CONFERENCES = (r"ACC|SEC|Big East|Big Ten|Big 1[02]|Big 12|Big Eight|Big Seven|Big Six|Big Five|Pac-?\s?\d+|Atlantic (?:10|Ten)|A-10|CAA|MAAC|"
               r"C-?USA|Conference USA|Sun Belt|MVC|Missouri Valley|Patriot League|Ivy(?: League)?|America East|WCC|West Coast Conference|WAC|MEAC|"
               r"SWAC|Big Sky|OVC|Ohio Valley|Mountain West|MWC|MW|MAC|Mid-American|Summit League|Big South|ECAC(?: \w+)?|Horizon League|ASUN|Atlantic Sun|"
               r"MCC|RMAC|Southland|SIAC|CIAA|NAC|SoCon|Southern Conference|Big West|SWC|Southwest Conference|PCAA|North Atlantic|NEC|"
               r"Northeast Conference|Southern States|AAC|American Athletic|Metro|Great Midwest|GSC|Gulf South|MVFC|PFL|MIAA|SLC|NSIC|MEC|GFC|"
               r"GLVC|GLIAC|LSC|NESCAC|OAC|SAC|Gateway|Yankee|Atlantic Coast|Southeastern|Big Ten|Skyline|Border|Western Athletic|Mid-Eastern|"
               r"Colonial|Mid-Continent|Trans America|TAAC|East Coast|Pioneer|Sunshine State|Peach Belt|Lone Star|PSAC|CCAA|PacWest|Canada West|OUA|AUS|RSEQ")
COLLEGE = re.compile(r"\bNCAA\b|\bCFP\b|\bBCS\b|\bNAIA\b|\bNJCAA\b|\bJUCO\b|\bNIT\b|National Invitation|\bWNIT\b|\bCBI\b|\bCIT\b|\bAIAW\b|\bCIAU\b|\bCWIAU\b|\bU SPORTS\b|"
                     r"\bCIS\b|Division (?:I|II|III)\b|I-AA|\bFCS\b|\bFBS\b|All-America|college|collegiate|Final Four|Wooden|Naismith College|"
                     r"Naismith (?:Men's|Women's)? ?(?:Player|Defensive)|Heisman|Maxwell|Outland|Lombardi|Biletnikoff|Doak Walker|Davey O'Brien|"
                     r"Bednarik|Nagurski|Butkus|Jim Thorpe Award|Lou Groza|Ray Guy|Golden Arm|Walter Camp|Rimington|Lott (?:IMPACT|Trophy)|"
                     r"Hobey Baker|Golden Spikes|Dick Howser|Wade Trophy|Honda|Senior CLASS|Bob Cousy|Jerry West Award|Karl Malone Award|"
                     r"Kareem Abdul-Jabbar Award|Julius Erving Award|Lute Olson|Oscar Robertson Trophy|Adolph Rupp|USBWA|NABC|Wayman Tisdale|"
                     r"(?:^|[\s(-])(?:" + CONFERENCES + r")\b(?! Network)", re.I)
# "First-team All-Big Ten": a conference name after "All-" is a college honour too.
# Senior national-team play is neither college nor youth: an Olympic or FIBA World Cup medal before an NBA debut is real.
PRO_BY_WING = {
    "nfl": re.compile(r"\b(?:NFL|AFL|AAFC|Super Bowl|All-Pro|Pro Bowl|All-AFL|All-AAFC|AFC|NFC)\b|Walter Payton Man|Bert Bell Award", re.I),
    # the American leagues only: "ABA League" is the Adriatic league, and the D-League / G League is the NBA's minor league
    "hoops": re.compile(r"^(?!.*(?:ABA League|D-League|G League|ABA National))(?:(?:NBA|WNBA|ABA|BAA)\b|All-(?:NBA|WNBA|ABA)\b)", re.I),
    "mlb": re.compile(r"Most Valuable Player|Cy Young|Rookie of the Year|Gold Glove|Silver Slugger|All-Star|World Series|Reliever of the Year|"
                      r"Comeback Player|Players Choice|Hank Aaron|Edgar Martinez|Roberto Clemente|Triple Crown|Rolaids|Babe Ruth Award|Lou Gehrig", re.I),
    "nhl": re.compile(r"Stanley Cup|Hart|Vezina|Norris|Calder|Conn Smythe|Art Ross|Lady Byng|Selke|Ted Lindsay|Lester B\. Pearson|Rocket Richard|"
                      r"William M\. Jennings|Jennings Trophy|King Clancy|Masterton|NHL|All-Star|WHA|Avco", re.I),
}


def level(name, wing=None):
    """-> "school", "youth", "college", "pro" (the wing's own major league) or None (anything else: other pro leagues, national
    teams, halls of fame, retired numbers)."""
    n = name or ""
    if SCHOOL.search(n): return "school"
    if YOUTH.search(n): return "youth"
    if COLLEGE.search(n): return "college"
    if wing and wing in PRO_BY_WING and PRO_BY_WING[wing].search(n): return "pro"
    return None
