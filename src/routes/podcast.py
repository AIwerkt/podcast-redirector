from flask import Blueprint, request, redirect, jsonify, render_template_string
from src.models.podcast import db, PodcastMapping, RedirectLog
from src.models.settings import AppSettings
import logging

podcast_bp = Blueprint('podcast', __name__)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@podcast_bp.route('/api/redirect/<language>')
def redirect_by_language(language):
    """Enhanced API endpoint for language-based podcast redirection with comprehensive fallback"""
    try:
        original_language = language
        fallback_used = None
        
        logger.info(f"🌍 Redirect request for language: {original_language}")
        
        # Step 1: Try exact match (preserves casing)
        mapping = PodcastMapping.query.filter_by(language=original_language).first()
        
        if mapping:
            logger.info(f"✅ Exact match found for: {original_language}")
        else:
            # Step 2: Regional fallback (nl-NL → nl)
            if '-' in original_language:
                base_language = original_language.split('-')[0]
                mapping = PodcastMapping.query.filter_by(language=base_language).first()
                if mapping:
                    fallback_used = f"regional_to_base:{original_language}->{base_language}"
                    logger.info(f"🔄 Regional fallback: {original_language} -> {base_language}")
            
            # Step 3: Default language fallback
            if not mapping:
                default_language = AppSettings.get_default_language()
                mapping = PodcastMapping.query.filter_by(language=default_language).first()
                if mapping:
                    fallback_used = f"to_default:{original_language}->{default_language}"
                    logger.info(f"🔄 Default fallback: {original_language} -> {default_language}")
            
            # Step 4: English fallback
            if not mapping:
                mapping = PodcastMapping.query.filter_by(language='en').first()
                if mapping:
                    fallback_used = f"to_english:{original_language}->en"
                    logger.info(f"🔄 English fallback: {original_language} -> en")
        
        if not mapping:
            logger.error(f"❌ No mapping found for: {original_language}")
            return jsonify({
                'error': 'No podcast mapping found',
                'original_language': original_language,
                'fallback_used': 'none'
            }), 404
        
        # Log the redirect
        try:
            redirect_log = RedirectLog(
                original_language=original_language,
                final_language=mapping.language,
                podcast_link=mapping.podcast_link,
                fallback_used=fallback_used,
                user_agent=request.headers.get('User-Agent', ''),
                ip_address=request.remote_addr
            )
            db.session.add(redirect_log)
            db.session.commit()
            logger.info(f"📊 Logged redirect: {original_language} -> {mapping.language}")
        except Exception as e:
            logger.error(f"Failed to log redirect: {e}")
            db.session.rollback()
        
        # Log fallback information
        if fallback_used:
            logger.info(f"🔄 Fallback used: {fallback_used}")
        
        logger.info(f"🎯 Redirecting to: {mapping.podcast_link}")
        
        return jsonify({
            'podcast_link': mapping.podcast_link,
            'language_used': mapping.language,
            'original_language': original_language,
            'fallback_used': fallback_used
        })
        
    except Exception as e:
        logger.error(f"Error in redirect_by_language: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/language-redirect', methods=['POST'])
def language_redirect():
    """Legacy API endpoint for backward compatibility"""
    try:
        data = request.get_json()
        if not data or 'language' not in data:
            return jsonify({'error': 'Language is required'}), 400
        
        language = data['language']
        return redirect_by_language(language)
        
    except Exception as e:
        logger.error(f"Error in language_redirect: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/mappings', methods=['GET'])
def get_mappings():
    """Get all podcast mappings"""
    try:
        mappings = PodcastMapping.query.all()
        return jsonify([mapping.to_dict() for mapping in mappings])
    except Exception as e:
        logger.error(f"Error getting mappings: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/mappings', methods=['POST'])
def add_mapping():
    """Add a new podcast mapping"""
    try:
        data = request.get_json()
        if not data or 'language' not in data or 'podcast_link' not in data:
            return jsonify({'error': 'Language and podcast_link are required'}), 400
        
        # Check if mapping already exists
        existing = PodcastMapping.query.filter_by(language=data['language']).first()
        if existing:
            return jsonify({'error': 'Mapping for this language already exists'}), 409
        
        mapping = PodcastMapping(
            language=data['language'],
            podcast_link=data['podcast_link']
        )
        db.session.add(mapping)
        db.session.commit()
        
        logger.info(f"✅ Added mapping: {data['language']} -> {data['podcast_link']}")
        return jsonify(mapping.to_dict()), 201
        
    except Exception as e:
        logger.error(f"Error adding mapping: {e}")
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/mappings/<int:mapping_id>', methods=['PUT'])
def update_mapping(mapping_id):
    """Update an existing podcast mapping"""
    try:
        mapping = PodcastMapping.query.get_or_404(mapping_id)
        data = request.get_json()
        
        if 'language' in data:
            mapping.language = data['language']
        if 'podcast_link' in data:
            mapping.podcast_link = data['podcast_link']
        
        db.session.commit()
        logger.info(f"✅ Updated mapping: {mapping.language} -> {mapping.podcast_link}")
        return jsonify(mapping.to_dict())
        
    except Exception as e:
        logger.error(f"Error updating mapping: {e}")
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/mappings/<int:mapping_id>', methods=['DELETE'])
def delete_mapping(mapping_id):
    """Delete a podcast mapping"""
    try:
        mapping = PodcastMapping.query.get_or_404(mapping_id)
        language = mapping.language
        db.session.delete(mapping)
        db.session.commit()
        
        logger.info(f"🗑️ Deleted mapping: {language}")
        return jsonify({'message': 'Mapping deleted successfully'})
        
    except Exception as e:
        logger.error(f"Error deleting mapping: {e}")
        db.session.rollback()
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/recent-activity')
def get_recent_activity():
    """Get recent redirect activity (last 10 items)"""
    try:
        recent_logs = RedirectLog.query.order_by(RedirectLog.timestamp.desc()).limit(10).all()
        return jsonify([log.to_dict() for log in recent_logs])
    except Exception as e:
        logger.error(f"Error getting recent activity: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@podcast_bp.route('/api/stats')
def get_stats():
    """Get basic statistics"""
    try:
        total_mappings = PodcastMapping.query.count()
        total_redirects = RedirectLog.query.count()
        unique_languages = db.session.query(RedirectLog.original_language).distinct().count()
        
        return jsonify({
            'total_mappings': total_mappings,
            'total_redirects': total_redirects,
            'unique_languages': unique_languages
        })
    except Exception as e:
        logger.error(f"Error getting stats: {e}")
        return jsonify({'error': 'Internal server error'}), 500

