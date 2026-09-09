from front import front_bp

@front_bp.app_template_filter('thum_pic')

def thum_pic_filter(filename):
    """Convert an original filename to its thumbnail filename.
    e.g. '3_org_avatar.png' → '3_thum_avatar.jpg'
    """
    if not filename or '_org_' not in filename:
        return filename
    name_no_ext = filename.rsplit('.', 1)[0]                 # 3_org_avatar
    return name_no_ext.replace('_org_', '_thum_', 1) + '.jpg'  # 3_thum_avatar.jpg