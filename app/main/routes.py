"""
Contains routes for main purpose of app
"""
from flask import render_template, flash, redirect, url_for, request, current_app
from flask_login import current_user, login_required
from prometheus_flask_exporter import PrometheusMetrics
from app import db
from app.main.forms import EditProfileForm, PostForm
from app.main import bp
from app.models import User, Post, utcnow

metrics = PrometheusMetrics(bp)
metrics.info('app_info', 'Application info', version='1.0.3')


@bp.before_request
def before_request():
    """
    update last_seen for User before handling request
    """
    if current_user.is_authenticated:
        current_user.last_seen = utcnow()
        current_app.logger.debug(f"{current_user} is authenticated")
        db.session.commit()



@bp.route('/', methods=['GET', 'POST'])
@bp.route('/index', methods=['GET', 'POST'])
@metrics.do_not_track()
@login_required 
def index():
    """
    Route for index page
    """
    form = PostForm()
    if form.validate_on_submit():
        post = Post(body=form.post.data, author=current_user)
        current_app.logger.debug(f"{post}")
        db.session.add(post)
        db.session.commit()
        flash('Your post is now live!')
        return redirect(url_for('main.index'))

    posts = current_user.posts.all()
    return render_template("index.html", title='Home Page', form=form,
                           posts=posts)



@bp.route('/explore')
@metrics.do_not_track()
@login_required
def explore():
    """
    Route for explore
    """
    posts = Post.query.order_by(Post.timestamp.desc()).all()
    return render_template('index.html', title='Explore', posts=posts)



@bp.route('/version')
@metrics.do_not_track()
def version():
    """
    Route for version
    """
    posts = Post.query.order_by(Post.timestamp.desc()).all()
    versionConf = current_app.config.get("APP_VERSION", "unknown")
    return render_template('version.html', title='Version', version=versionConf, posts=posts)

@bp.route('/troublemaker')
def troublemaker():
    """
    Route for causing a 5xx error code
    """
    #time = datetime.datetime.now()
    #string = f"Bad request 400 error occured at: {time}!"
    #return string, 400
    abort(500) # pylint: disable=undefined-variable


@bp.route('/user/<username>')
@metrics.do_not_track()
@login_required
def user(username):
    """
    Route for user
    """
    user_ = User.query.filter_by(username=username).first_or_404()
    posts = current_user.posts.all()
    return render_template('user.html', user=user_, posts=posts)



@bp.route('/edit_profile', methods=['GET', 'POST'])
@metrics.do_not_track()
@login_required
def edit_profile():
    """
    Route for editing user profile
    """
    form = EditProfileForm(current_user.username)
    if form.validate_on_submit(): #pylint: disable=no-else-return
        current_user.username = form.username.data
        current_user.about_me = form.about_me.data
        db.session.commit()
        flash('Your changes have been saved.')
        return redirect(url_for('main.edit_profile'))
    elif request.method == 'GET':
        form.username.data = current_user.username
        form.about_me.data = current_user.about_me
    return render_template('edit_profile.html', title='Edit Profile',
                           form=form)



@bp.route('/metrics', methods=['GET', 'POST'])
@metrics.do_not_track()
@metrics.summary('requests_by_status', 'Request latencies by status',
                 labels={'status': lambda r: r.status_code})
@metrics.histogram('requests_by_status_and_path', 'Request latencies by status and path',
                   labels={'status': lambda r: r.status_code, 'path': lambda: request.path})
def echo_status(status):
    """
    Route for displaying metrics
    """
    # return 'Status: %s' % status, status
    return f"Status: {status}, {status}"
