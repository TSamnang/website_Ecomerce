from extensions import db


DEFAULT_ABOUT_STORY = (
    "TechNova is a leading computer store founded in 2020. We're dedicated to "
    "providing premium tech products and exceptional customer service. Our mission "
    "is to make cutting-edge technology accessible to everyone."
)

DEFAULT_ABOUT_VALUES = (
    "Quality: We only sell authentic, high-quality products\n"
    "Innovation: We stay ahead with the latest tech trends\n"
    "Customer First: Your satisfaction is our priority\n"
    "Reliability: Fast shipping and excellent support"
)

DEFAULT_BUSINESS_HOURS = (
    "Monday - Friday: 9:00 AM - 6:00 PM\n"
    "Saturday: 10:00 AM - 4:00 PM\n"
    "Sunday: Closed"
)

DEFAULT_HERO_EYEBROW = "New Collection 2025"
DEFAULT_HERO_TITLE_LINE1 = "POWER YOUR"
DEFAULT_HERO_TITLE_LINE2 = "FUTURE"
DEFAULT_HERO_TITLE_LINE3 = "TECH"
DEFAULT_HERO_SUBTITLE = (
    "Discover cutting-edge laptops, desktops, and accessories engineered for "
    "performance. Built for creators, gamers, and professionals."
)
DEFAULT_HERO_STAT1_NUM = "500+"
DEFAULT_HERO_STAT1_LABEL = "Products"
DEFAULT_HERO_STAT2_NUM = "50K+"
DEFAULT_HERO_STAT2_LABEL = "Customers"
DEFAULT_HERO_STAT3_NUM = "24/7"
DEFAULT_HERO_STAT3_LABEL = "Support"


class SiteSetting(db.Model):
    __tablename__ = "site_setting"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    store_name = db.Column(db.String(120), nullable=False, default="TechNova")
    tagline = db.Column(
        db.String(255),
        nullable=True,
        default="Next-gen computers & tech gear for everyone.",
    )
    logo = db.Column(db.String(255), nullable=True)

    # Contact Us
    contact_address = db.Column(
        db.String(255),
        nullable=True,
        default="123 Tech Street, Silicon Valley, CA 94025",
    )
    contact_phone = db.Column(
        db.String(60),
        nullable=True,
        default="+1 (555) 123-4567",
    )
    contact_email = db.Column(
        db.String(120),
        nullable=True,
        default="support@technova.com",
    )
    business_hours = db.Column(
        db.Text,
        nullable=True,
        default=DEFAULT_BUSINESS_HOURS,
    )

    # About Us
    about_story = db.Column(
        db.Text,
        nullable=True,
        default=DEFAULT_ABOUT_STORY,
    )
    about_values = db.Column(
        db.Text,
        nullable=True,
        default=DEFAULT_ABOUT_VALUES,
    )

    # Homepage Hero
    hero_eyebrow = db.Column(db.String(120), nullable=True, default=DEFAULT_HERO_EYEBROW)
    hero_title_line1 = db.Column(db.String(80), nullable=True, default=DEFAULT_HERO_TITLE_LINE1)
    hero_title_line2 = db.Column(db.String(80), nullable=True, default=DEFAULT_HERO_TITLE_LINE2)
    hero_title_line3 = db.Column(db.String(80), nullable=True, default=DEFAULT_HERO_TITLE_LINE3)
    hero_subtitle = db.Column(db.Text, nullable=True, default=DEFAULT_HERO_SUBTITLE)
    hero_image = db.Column(db.String(255), nullable=True)
    hero_stat1_num = db.Column(db.String(30), nullable=True, default=DEFAULT_HERO_STAT1_NUM)
    hero_stat1_label = db.Column(db.String(60), nullable=True, default=DEFAULT_HERO_STAT1_LABEL)
    hero_stat2_num = db.Column(db.String(30), nullable=True, default=DEFAULT_HERO_STAT2_NUM)
    hero_stat2_label = db.Column(db.String(60), nullable=True, default=DEFAULT_HERO_STAT2_LABEL)
    hero_stat3_num = db.Column(db.String(30), nullable=True, default=DEFAULT_HERO_STAT3_NUM)
    hero_stat3_label = db.Column(db.String(60), nullable=True, default=DEFAULT_HERO_STAT3_LABEL)

    @classmethod
    def get_settings(cls):
        setting = cls.query.first()
        if not setting:
            setting = cls(
                store_name="TechNova",
                tagline="Next-gen computers & tech gear for everyone.",
                logo=None,
                contact_address="123 Tech Street, Silicon Valley, CA 94025",
                contact_phone="+1 (555) 123-4567",
                contact_email="support@technova.com",
                business_hours=DEFAULT_BUSINESS_HOURS,
                about_story=DEFAULT_ABOUT_STORY,
                about_values=DEFAULT_ABOUT_VALUES,
                hero_eyebrow=DEFAULT_HERO_EYEBROW,
                hero_title_line1=DEFAULT_HERO_TITLE_LINE1,
                hero_title_line2=DEFAULT_HERO_TITLE_LINE2,
                hero_title_line3=DEFAULT_HERO_TITLE_LINE3,
                hero_subtitle=DEFAULT_HERO_SUBTITLE,
                hero_image=None,
                hero_stat1_num=DEFAULT_HERO_STAT1_NUM,
                hero_stat1_label=DEFAULT_HERO_STAT1_LABEL,
                hero_stat2_num=DEFAULT_HERO_STAT2_NUM,
                hero_stat2_label=DEFAULT_HERO_STAT2_LABEL,
                hero_stat3_num=DEFAULT_HERO_STAT3_NUM,
                hero_stat3_label=DEFAULT_HERO_STAT3_LABEL,
            )
            db.session.add(setting)
            db.session.commit()
        return setting

    def values_list(self):
        """Parse newline-separated about_values into (label, detail) tuples."""
        items = []
        for raw_line in (self.about_values or "").splitlines():
            line = raw_line.strip()
            if not line:
                continue
            if ":" in line:
                label, detail = line.split(":", 1)
                items.append((label.strip(), detail.strip()))
            else:
                items.append(("", line))
        return items

    def to_dict(self):
        return {
            "id": self.id,
            "store_name": self.store_name or "TechNova",
            "tagline": self.tagline or "",
            "logo": self.logo or "",
            "contact_address": self.contact_address or "",
            "contact_phone": self.contact_phone or "",
            "contact_email": self.contact_email or "",
            "business_hours": self.business_hours or "",
            "about_story": self.about_story or "",
            "about_values": self.about_values or "",
            "hero_eyebrow": self.hero_eyebrow if self.hero_eyebrow is not None else DEFAULT_HERO_EYEBROW,
            "hero_title_line1": self.hero_title_line1 if self.hero_title_line1 is not None else DEFAULT_HERO_TITLE_LINE1,
            "hero_title_line2": self.hero_title_line2 if self.hero_title_line2 is not None else DEFAULT_HERO_TITLE_LINE2,
            "hero_title_line3": self.hero_title_line3 if self.hero_title_line3 is not None else DEFAULT_HERO_TITLE_LINE3,
            "hero_subtitle": self.hero_subtitle if self.hero_subtitle is not None else DEFAULT_HERO_SUBTITLE,
            "hero_image": self.hero_image or "",
            "hero_stat1_num": self.hero_stat1_num if self.hero_stat1_num is not None else DEFAULT_HERO_STAT1_NUM,
            "hero_stat1_label": self.hero_stat1_label if self.hero_stat1_label is not None else DEFAULT_HERO_STAT1_LABEL,
            "hero_stat2_num": self.hero_stat2_num if self.hero_stat2_num is not None else DEFAULT_HERO_STAT2_NUM,
            "hero_stat2_label": self.hero_stat2_label if self.hero_stat2_label is not None else DEFAULT_HERO_STAT2_LABEL,
            "hero_stat3_num": self.hero_stat3_num if self.hero_stat3_num is not None else DEFAULT_HERO_STAT3_NUM,
            "hero_stat3_label": self.hero_stat3_label if self.hero_stat3_label is not None else DEFAULT_HERO_STAT3_LABEL,
        }
