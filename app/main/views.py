from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from app import db
from app.models import User, Post, Category, Tag, Comment
from app.main import main
from sqlalchemy import or_

@main.route('/')
def index():
    page = request.args.get('page', 1, type=int)
    search_query = request.args.get('q', '')
    
    query = Post.query.filter_by(status='published')
    
    if search_query:
        query = query.filter(
            or_(
                Post.title.contains(search_query),
                Post.content.contains(search_query),
                Post.summary.contains(search_query)
            )
        )
    
    pagination = query.order_by(Post.created_at.desc()).paginate(
        page=page, 
        per_page=current_app.config['POSTS_PER_PAGE'],
        error_out=False
    )
    posts = pagination.items
    
    categories = Category.query.all()
    recent_posts = Post.query.filter_by(status='published').order_by(Post.created_at.desc()).limit(5).all()
    tags = Tag.query.all()
    
    return render_template('main/index.html', 
                          posts=posts, 
                          pagination=pagination,
                          categories=categories,
                          recent_posts=recent_posts,
                          tags=tags,
                          search_query=search_query)

@main.route('/post/<int:post_id>')
def post(post_id):
    post = Post.query.get_or_404(post_id)
    if post.status != 'published':
        flash('该文章不存在或未发布', 'warning')
        return redirect(url_for('main.index'))
    
    post.views += 1
    db.session.commit()
    
    comments = Comment.query.filter_by(post_id=post_id, is_approved=True).order_by(Comment.created_at.desc()).all()
    categories = Category.query.all()
    recent_posts = Post.query.filter_by(status='published').order_by(Post.created_at.desc()).limit(5).all()
    tags = Tag.query.all()
    
    return render_template('main/post.html', 
                          post=post, 
                          comments=comments,
                          categories=categories,
                          recent_posts=recent_posts,
                          tags=tags)

@main.route('/category/<int:category_id>')
def category(category_id):
    category = Category.query.get_or_404(category_id)
    page = request.args.get('page', 1, type=int)
    
    pagination = Post.query.filter_by(category_id=category_id, status='published').order_by(
        Post.created_at.desc()
    ).paginate(
        page=page, 
        per_page=current_app.config['POSTS_PER_PAGE'],
        error_out=False
    )
    posts = pagination.items
    
    categories = Category.query.all()
    recent_posts = Post.query.filter_by(status='published').order_by(Post.created_at.desc()).limit(5).all()
    tags = Tag.query.all()
    
    return render_template('main/category.html', 
                          category=category,
                          posts=posts, 
                          pagination=pagination,
                          categories=categories,
                          recent_posts=recent_posts,
                          tags=tags)

@main.route('/tag/<int:tag_id>')
def tag(tag_id):
    tag = Tag.query.get_or_404(tag_id)
    page = request.args.get('page', 1, type=int)
    
    pagination = Post.query.filter(
        Post.tags.contains(tag),
        Post.status == 'published'
    ).order_by(
        Post.created_at.desc()
    ).paginate(
        page=page, 
        per_page=current_app.config['POSTS_PER_PAGE'],
        error_out=False
    )
    posts = pagination.items
    
    categories = Category.query.all()
    recent_posts = Post.query.filter_by(status='published').order_by(Post.created_at.desc()).limit(5).all()
    tags = Tag.query.all()
    
    return render_template('main/tag.html', 
                          tag=tag,
                          posts=posts, 
                          pagination=pagination,
                          categories=categories,
                          recent_posts=recent_posts,
                          tags=tags)

@main.route('/post/<int:post_id>/comment', methods=['POST'])
def add_comment(post_id):
    post = Post.query.get_or_404(post_id)
    if post.status != 'published':
        flash('该文章不存在', 'danger')
        return redirect(url_for('main.index'))
    
    content = request.form.get('content')
    author_name = request.form.get('author_name')
    author_email = request.form.get('author_email')
    
    if not content:
        flash('评论内容不能为空', 'danger')
        return redirect(url_for('main.post', post_id=post_id))
    
    comment = Comment(
        content=content,
        author_name=author_name,
        author_email=author_email,
        post_id=post_id
    )
    
    if current_user.is_authenticated:
        comment.author_id = current_user.id
        comment.is_approved = True
    
    db.session.add(comment)
    db.session.commit()
    
    if current_user.is_authenticated:
        flash('评论发表成功！', 'success')
    else:
        flash('评论已提交，等待审核', 'info')
    
    return redirect(url_for('main.post', post_id=post_id))

@main.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for('admin.dashboard'))
        return redirect(url_for('main.index'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        
        if user and user.verify_password(password):
            login_user(user)
            next_page = request.args.get('next')
            if user.is_admin:
                return redirect(next_page or url_for('admin.dashboard'))
            return redirect(next_page or url_for('main.index'))
        else:
            flash('用户名或密码错误', 'danger')
    
    return render_template('main/login.html')

@main.route('/logout')
@login_required
def logout():
    logout_user()
    flash('您已成功退出登录', 'info')
    return redirect(url_for('main.index'))
