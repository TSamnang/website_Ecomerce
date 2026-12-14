from admin import admin_bp
from flask import render_template, request, redirect, url_for, flash
from extensions import db
from models import SiteSetting
from helper import (
    login_required,
    save_site_logo,
    save_site_hero_image,
    delete_site_logo,
)


@admin_bp.get('/settings')
@login_required
def admin_settings():
    settings = SiteSetting.get_settings()
    return render_template(
        'admin/settings/index.html',
        module='settings',
        settings=settings.to_dict(),
    )


@admin_bp.post('/settings')
@login_required
def update_settings():
    settings = SiteSetting.get_settings()

    store_name = (request.form.get('store_name') or '').strip()
    tagline = (request.form.get('tagline') or '').strip()
    contact_address = (request.form.get('contact_address') or '').strip()
    contact_phone = (request.form.get('contact_phone') or '').strip()
    contact_email = (request.form.get('contact_email') or '').strip()
    business_hours = (request.form.get('business_hours') or '').strip()
    about_story = (request.form.get('about_story') or '').strip()
    about_values = (request.form.get('about_values') or '').strip()
    remove_logo = request.form.get('remove_logo') == '1'

    # Homepage Hero fields
    hero_eyebrow = (request.form.get('hero_eyebrow') or '').strip()
    hero_title_line1 = (request.form.get('hero_title_line1') or '').strip()
    hero_title_line2 = (request.form.get('hero_title_line2') or '').strip()
    hero_title_line3 = (request.form.get('hero_title_line3') or '').strip()
    hero_subtitle = (request.form.get('hero_subtitle') or '').strip()
    hero_stat1_num = (request.form.get('hero_stat1_num') or '').strip()
    hero_stat1_label = (request.form.get('hero_stat1_label') or '').strip()
    hero_stat2_num = (request.form.get('hero_stat2_num') or '').strip()
    hero_stat2_label = (request.form.get('hero_stat2_label') or '').strip()
    hero_stat3_num = (request.form.get('hero_stat3_num') or '').strip()
    hero_stat3_label = (request.form.get('hero_stat3_label') or '').strip()
    remove_hero_image = request.form.get('remove_hero_image') == '1'

    preview = {
        **settings.to_dict(),
        "store_name": store_name,
        "tagline": tagline,
        "contact_address": contact_address,
        "contact_phone": contact_phone,
        "contact_email": contact_email,
        "business_hours": business_hours,
        "about_story": about_story,
        "about_values": about_values,
        "hero_eyebrow": hero_eyebrow,
        "hero_title_line1": hero_title_line1,
        "hero_title_line2": hero_title_line2,
        "hero_title_line3": hero_title_line3,
        "hero_subtitle": hero_subtitle,
        "hero_stat1_num": hero_stat1_num,
        "hero_stat1_label": hero_stat1_label,
        "hero_stat2_num": hero_stat2_num,
        "hero_stat2_label": hero_stat2_label,
        "hero_stat3_num": hero_stat3_num,
        "hero_stat3_label": hero_stat3_label,
    }

    if not store_name:
        return render_template(
            'admin/settings/index.html',
            module='settings',
            settings=preview,
            error="Store name is required.",
        )

    old_logo = settings.logo
    new_logo_path = None
    logo_file = request.files.get('logo')

    if logo_file and logo_file.filename:
        new_logo_path = save_site_logo(logo_file)
        if not new_logo_path:
            return render_template(
                'admin/settings/index.html',
                module='settings',
                settings=preview,
                error="Invalid logo image. Allowed formats: png, jpg, jpeg, gif, webp.",
            )

    old_hero_image = settings.hero_image
    new_hero_image_path = None
    hero_file = request.files.get('hero_image')

    if hero_file and hero_file.filename:
        new_hero_image_path = save_site_hero_image(hero_file)
        if not new_hero_image_path:
            if new_logo_path:
                delete_site_logo(new_logo_path)
            return render_template(
                'admin/settings/index.html',
                module='settings',
                settings=preview,
                error="Invalid hero image. Allowed formats: png, jpg, jpeg, gif, webp.",
            )

    settings.store_name = store_name
    settings.tagline = tagline
    settings.contact_address = contact_address
    settings.contact_phone = contact_phone
    settings.contact_email = contact_email
    settings.business_hours = business_hours
    settings.about_story = about_story
    settings.about_values = about_values

    settings.hero_eyebrow = hero_eyebrow
    settings.hero_title_line1 = hero_title_line1
    settings.hero_title_line2 = hero_title_line2
    settings.hero_title_line3 = hero_title_line3
    settings.hero_subtitle = hero_subtitle
    settings.hero_stat1_num = hero_stat1_num
    settings.hero_stat1_label = hero_stat1_label
    settings.hero_stat2_num = hero_stat2_num
    settings.hero_stat2_label = hero_stat2_label
    settings.hero_stat3_num = hero_stat3_num
    settings.hero_stat3_label = hero_stat3_label

    if new_logo_path:
        settings.logo = new_logo_path
    elif remove_logo:
        settings.logo = None

    if new_hero_image_path:
        settings.hero_image = new_hero_image_path
    elif remove_hero_image:
        settings.hero_image = None

    db.session.commit()

    if old_logo and (new_logo_path or remove_logo) and old_logo != settings.logo:
        delete_site_logo(old_logo)

    if old_hero_image and (new_hero_image_path or remove_hero_image) and old_hero_image != settings.hero_image:
        delete_site_logo(old_hero_image)

    flash("Store settings updated successfully.", "success")
    return redirect(url_for('admin_bp.admin_settings'))
