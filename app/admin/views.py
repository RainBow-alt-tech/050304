from flask import render_template, redirect, url_for, flash, request, current_app
from flask_login import login_required, current_user
from app import db
from app.models import User, Post, Category, Tag, Comment
from app.admin import admin, admin_required
from datetime import datetime, timedelta
from sqlalchemy import func
import re

def slugify(text):
    text = re.sub(r'[^\w\s-]', '', text).strip().lower()
    return re.sub(r'[-\s]+', '-', text)

@admin.route('/')
@login_required
@admin_required
def dashboard():
    total_posts = Post.query.count()
    published_posts = Post.query.filter_by(status='published').count()
    draft_posts = Post.query.filter_by(status='draft').count()
    total_comments = Comment.query.count()
    approved_comments = Comment.query.filter_by(is_approved=True).count()
    pending_comments = Comment.query.filter_by(is_approved=False).count()
    total_categories = Category.query.count()
    total_tags = Tag.query.count()
    total_users = User.query.count()
    
    today = datetime.utcnow().date()
    week_ago = today - timedelta(days=7)
    
    posts_this_week = Post.query.filter(Post.created_at >= week_ago).count()
    comments_this_week = Comment.query.filter(Comment.created_at >= week_ago).count()
    
    recent_posts = Post.query.order_by(Post.created_at.desc()).limit(5).all()
    recent_comments = Comment.query.order_by(Comment.created_at.desc()).limit(5).all()
    
    popular_posts = Post.query.filter_by(status='published').order_by(Post.views.desc()).limit(5).all()
    
    return render_template('admin/dashboard.html',
                          total_posts=total_posts,
                          published_posts=published_posts,
                          draft_posts=draft_posts,
                          total_comments=total_comments,
                          approved_comments=approved_comments,
                          pending_comments=pending_comments,
                          total_categories=total_categories,
                          total_tags=total_tags,
                          total_users=total_users,
                          posts_this_week=posts_this_week,
                          comments_this_week=comments_this_week,
                          recent_posts=recent_posts,
                          recent_comments=recent_comments,
                          popular_posts=popular_posts)

@admin.route('/posts')
@login_required
@admin_required
def posts():
    page = request.args.get('page', 1, type=int)
    status = request.args.get('status', '')
    category_id = request.args.get('category', 0, type=int)
    search = request.args.get('search', '')
    
    query = Post.query
    
    if status:
        query = query.filter_by(status=status)
    if category_id > 0:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(
            Post.title.contains(search) | 
            Post.content.contains(search)
        )
    
    pagination = query.order_by(Post.created_at.desc()).paginate(
        page=page, 
        per_page=current_app.config['POSTS_PER_PAGE'],
        error_out=False
    )
    posts = pagination.items
    
    categories = Category.query.all()
    
    return render_template('admin/posts.html',
                          posts=posts,
                          pagination=pagination,
                          categories=categories,
                          current_status=status,
                          current_category=category_id,
                          search_query=search)

@admin.route('/posts/new', methods=['GET', 'POST'])
@login_required
@admin_required
def new_post():
    if request.method == 'POST':
        title = request.form.get('title')
        content = request.form.get('content')
        summary = request.form.get('summary')
        status = request.form.get('status')
        category_id = request.form.get('category_id', type=int)
        tag_ids = request.form.getlist('tags', type=int)
        featured_image = request.form.get('featured_image')
        
        if not title or not content:
            flash('标题和内容不能为空', 'danger')
            return redirect(url_for('admin.new_post'))
        
        slug = slugify(title)
        existing_post = Post.query.filter_by(slug=slug).first()
        if existing_post:
            slug = f"{slug}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
        
        post = Post(
            title=title,
            slug=slug,
            content=content,
            summary=summary,
            status=status,
            category_id=category_id if category_id else None,
            featured_image=featured_image,
            author_id=current_user.id
        )
        
        if tag_ids:
            tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
            post.tags = tags
        
        db.session.add(post)
        db.session.commit()
        
        flash('文章创建成功！', 'success')
        return redirect(url_for('admin.edit_post', post_id=post.id))
    
    categories = Category.query.all()
    tags = Tag.query.all()
    
    return render_template('admin/post_form.html',
                          post=None,
                          categories=categories,
                          tags=tags)

@admin.route('/posts/<int:post_id>/edit', methods=['GET', 'POST'])
@login_required
@admin_required
def edit_post(post_id):
    post = Post.query.get_or_404(post_id)
    
    if request.method == 'POST':
        post.title = request.form.get('title')
        post.content = request.form.get('content')
        post.summary = request.form.get('summary')
        post.status = request.form.get('status')
        post.category_id = request.form.get('category_id', type=int) or None
        post.featured_image = request.form.get('featured_image')
        post.updated_at = datetime.utcnow()
        
        tag_ids = request.form.getlist('tags', type=int)
        if tag_ids:
            tags = Tag.query.filter(Tag.id.in_(tag_ids)).all()
            post.tags = tags
        else:
            post.tags = []
        
        db.session.commit()
        
        flash('文章更新成功！', 'success')
        return redirect(url_for('admin.edit_post', post_id=post.id))
    
    categories = Category.query.all()
    tags = Tag.query.all()
    selected_tag_ids = [tag.id for tag in post.tags]
    
    return render_template('admin/post_form.html',
                          post=post,
                          categories=categories,
                          tags=tags,
                          selected_tag_ids=selected_tag_ids)

@admin.route('/posts/<int:post_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_post(post_id):
    post = Post.query.get_or_404(post_id)
    db.session.delete(post)
    db.session.commit()
    flash('文章已删除', 'success')
    return redirect(url_for('admin.posts'))

@admin.route('/categories')
@login_required
@admin_required
def categories():
    categories = Category.query.order_by(Category.created_at.desc()).all()
    return render_template('admin/categories.html', categories=categories)

@admin.route('/categories/new', methods=['POST'])
@login_required
@admin_required
def new_category():
    name = request.form.get('name')
    description = request.form.get('description')
    
    if not name:
        flash('分类名称不能为空', 'danger')
        return redirect(url_for('admin.categories'))
    
    if Category.query.filter_by(name=name).first():
        flash('该分类已存在', 'danger')
        return redirect(url_for('admin.categories'))
    
    category = Category(name=name, description=description)
    db.session.add(category)
    db.session.commit()
    
    flash('分类创建成功！', 'success')
    return redirect(url_for('admin.categories'))

@admin.route('/categories/<int:category_id>/edit', methods=['POST'])
@login_required
@admin_required
def edit_category(category_id):
    category = Category.query.get_or_404(category_id)
    name = request.form.get('name')
    description = request.form.get('description')
    
    if not name:
        flash('分类名称不能为空', 'danger')
        return redirect(url_for('admin.categories'))
    
    existing = Category.query.filter_by(name=name).first()
    if existing and existing.id != category_id:
        flash('该分类名称已存在', 'danger')
        return redirect(url_for('admin.categories'))
    
    category.name = name
    category.description = description
    db.session.commit()
    
    flash('分类更新成功！', 'success')
    return redirect(url_for('admin.categories'))

@admin.route('/categories/<int:category_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_category(category_id):
    category = Category.query.get_or_404(category_id)
    
    if category.posts.count() > 0:
        flash('该分类下还有文章，无法删除', 'danger')
        return redirect(url_for('admin.categories'))
    
    db.session.delete(category)
    db.session.commit()
    flash('分类已删除', 'success')
    return redirect(url_for('admin.categories'))

@admin.route('/tags')
@login_required
@admin_required
def tags():
    tags = Tag.query.order_by(Tag.created_at.desc()).all()
    return render_template('admin/tags.html', tags=tags)

@admin.route('/tags/new', methods=['POST'])
@login_required
@admin_required
def new_tag():
    name = request.form.get('name')
    
    if not name:
        flash('标签名称不能为空', 'danger')
        return redirect(url_for('admin.tags'))
    
    if Tag.query.filter_by(name=name).first():
        flash('该标签已存在', 'danger')
        return redirect(url_for('admin.tags'))
    
    tag = Tag(name=name)
    db.session.add(tag)
    db.session.commit()
    
    flash('标签创建成功！', 'success')
    return redirect(url_for('admin.tags'))

@admin.route('/tags/<int:tag_id>/edit', methods=['POST'])
@login_required
@admin_required
def edit_tag(tag_id):
    tag = Tag.query.get_or_404(tag_id)
    name = request.form.get('name')
    
    if not name:
        flash('标签名称不能为空', 'danger')
        return redirect(url_for('admin.tags'))
    
    existing = Tag.query.filter_by(name=name).first()
    if existing and existing.id != tag_id:
        flash('该标签名称已存在', 'danger')
        return redirect(url_for('admin.tags'))
    
    tag.name = name
    db.session.commit()
    
    flash('标签更新成功！', 'success')
    return redirect(url_for('admin.tags'))

@admin.route('/tags/<int:tag_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_tag(tag_id):
    tag = Tag.query.get_or_404(tag_id)
    db.session.delete(tag)
    db.session.commit()
    flash('标签已删除', 'success')
    return redirect(url_for('admin.tags'))

@admin.route('/comments')
@login_required
@admin_required
def comments():
    page = request.args.get('page', 1, type=int)
    is_approved = request.args.get('approved', None)
    
    query = Comment.query
    
    if is_approved is not None:
        query = query.filter_by(is_approved=is_approved.lower() == 'true')
    
    pagination = query.order_by(Comment.created_at.desc()).paginate(
        page=page, 
        per_page=current_app.config['POSTS_PER_PAGE'],
        error_out=False
    )
    comments = pagination.items
    
    return render_template('admin/comments.html',
                          comments=comments,
                          pagination=pagination,
                          current_approved=is_approved)

@admin.route('/comments/<int:comment_id>/approve', methods=['POST'])
@login_required
@admin_required
def approve_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    comment.is_approved = True
    db.session.commit()
    flash('评论已审核通过', 'success')
    return redirect(url_for('admin.comments'))

@admin.route('/comments/<int:comment_id>/delete', methods=['POST'])
@login_required
@admin_required
def delete_comment(comment_id):
    comment = Comment.query.get_or_404(comment_id)
    db.session.delete(comment)
    db.session.commit()
    flash('评论已删除', 'success')
    return redirect(url_for('admin.comments'))

@admin.route('/users')
@login_required
@admin_required
def users():
    users = User.query.order_by(User.created_at.desc()).all()
    return render_template('admin/users.html', users=users)

@admin.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        
        if not username or not email:
            flash('用户名和邮箱不能为空', 'danger')
            return redirect(url_for('admin.profile'))
        
        existing = User.query.filter_by(username=username).first()
        if existing and existing.id != current_user.id:
            flash('该用户名已存在', 'danger')
            return redirect(url_for('admin.profile'))
        
        existing = User.query.filter_by(email=email).first()
        if existing and existing.id != current_user.id:
            flash('该邮箱已存在', 'danger')
            return redirect(url_for('admin.profile'))
        
        current_user.username = username
        current_user.email = email
        
        if password:
            current_user.password = password
        
        db.session.commit()
        flash('个人信息更新成功！', 'success')
        return redirect(url_for('admin.profile'))
    
    return render_template('admin/profile.html', user=current_user)
