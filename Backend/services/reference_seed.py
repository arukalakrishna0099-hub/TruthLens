"""
Sample reference database.

HONESTY NOTE: These are SAMPLE/DEMO records written by the TruthLens author as short
summaries of widely documented facts. They are NOT scraped news articles, so they have
no URL and no publication date (left NULL on purpose - we never invent either). Replace or
extend them with real, properly attributed records using `python -m backend.scripts.import_references`.
"""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models.orm import ReferenceSource

SAMPLE_SOURCE = "TruthLens sample record (author-written demo)"

SAMPLES = [
    ("Science", "Earth's orbit around the Sun",
     "The Earth orbits the Sun once roughly every 365.25 days, which is why a leap day is added to the calendar about every four years."),
    ("Science", "Boiling point of water",
     "At standard atmospheric pressure at sea level, pure water boils at 100 degrees Celsius. At higher altitudes the boiling point is lower because air pressure is lower."),
    ("Science", "The Great Wall of China and the Moon",
     "The claim that the Great Wall of China is visible to the naked eye from the Moon is a myth. The wall is long but very narrow, and astronauts have said it cannot be seen from the Moon."),
    ("Science", "Humans use only 10 percent of the brain",
     "The idea that humans use only ten percent of their brains is a myth. Brain imaging shows activity across virtually all brain regions, and damage to almost any area has some effect."),
    ("Science", "Lightning striking the same place",
     "Lightning can and often does strike the same place more than once. Tall structures such as skyscrapers and towers are struck many times each year."),
    ("Health", "Antibiotics and viral infections",
     "Antibiotics treat bacterial infections and do not work against viruses. Common colds and influenza are caused by viruses, so antibiotics are not an effective treatment for them."),
    ("Health", "How vaccines work",
     "Vaccines train the immune system to recognise a specific pathogen by exposing it to a harmless piece or weakened form of it, so the body can respond faster if it later meets the real pathogen."),
    ("Health", "mRNA vaccines and human DNA",
     "mRNA vaccines deliver instructions that cells use to make a protein and are then broken down. The mRNA does not enter the cell nucleus where DNA is stored and does not alter a person's DNA."),
    ("Technology", "5G networks and viruses",
     "5G mobile networks use radio waves, which cannot carry or spread viruses. Viruses spread between living organisms and mobile network technology does not transmit them."),
    ("Environment", "Fossil fuels and carbon dioxide",
     "Burning fossil fuels such as coal, oil and gas releases carbon dioxide, a greenhouse gas that traps heat in the atmosphere and contributes to rising global average temperatures."),
    ("Politics", "How a US president is elected",
     "The President of the United States is chosen by the Electoral College. There are 538 electors in total and a candidate needs at least 270 electoral votes to win."),
    ("Politics", "Constitution of India comes into effect",
     "The Constitution of India came into effect on 26 January 1950, which is celebrated every year in India as Republic Day."),
    ("History", "Apollo 11 Moon landing",
     "Apollo 11 landed the first humans on the Moon on 20 July 1969. Neil Armstrong and Buzz Aldrin walked on the lunar surface while Michael Collins remained in lunar orbit."),
]


def seed_reference_sources(db: Session) -> int:
    if db.scalar(select(func.count()).select_from(ReferenceSource)):
        return 0
    for cat, title, content in SAMPLES:
        db.add(ReferenceSource(source_name=SAMPLE_SOURCE, article_title=title, article_url=None,
                               publication_date=None, article_content=content,
                               source_category=cat, is_sample=1))
    db.commit()
    return len(SAMPLES)
