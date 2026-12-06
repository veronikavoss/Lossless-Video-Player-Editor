"""
Internationalization (i18n) module for MKV Lossless Editor.
Supports Korean, English, Japanese, and Simplified Chinese.
Language preferences are stored and loaded via QSettings.
"""

import os
import sys
from PySide6.QtCore import QSettings

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(os.path.abspath(sys.executable))
else:
    _BASE_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(_BASE_DIR, "config.ini")

SUPPORTED_LANGUAGES = {
    "ko": "한국어 (Korean)",
    "en": "English",
    "ja": "日本語 (Japanese)",
    "zh": "简体中文 (Chinese)"
}

TRANSLATIONS = {
    "ko": {
        # App Title
        "app_title": "Lossless Video Player Editor v1.0",
        "app_title_file": "Lossless Video Player Editor v1.0 - {name}",
        "multi_merge_title": "Lossless Video Player Editor v1.0 - 다중 파일 병합 모드",
        
        # Tooltips - Playback controls
        "tooltip_pre_frame": "1프레임 뒤로 (D)",
        "tooltip_rewind": "이전 키프레임 (←)",
        "tooltip_play": "재생 (Space)",
        "tooltip_pause": "일시정지 (Space)",
        "tooltip_play_or_open": "재생 / 닫힌 상태에선 열기 (Space)",
        "tooltip_stop": "정지 및 초기화 (Esc)",
        "tooltip_fast_forward": "다음 키프레임 (→)",
        "tooltip_next_frame": "1프레임 앞으로 (F)",
        "tooltip_open": "파일 열기 (Ctrl+O)",
        "tooltip_mute": "음소거 토글 (M)",
        "tooltip_unmute": "음소거 해제 (M)",
        
        # Tooltips - Cut controls
        "tooltip_set_start": "시작점 ([)",
        "tooltip_set_end": "끝점 (])",
        "tooltip_jump_start": "시작점으로 이동 (,)",
        "tooltip_jump_end": "끝점으로 이동 (.)",
        "tooltip_inverse": "선택 영역 반전",
        "tooltip_clear": "선택 초기화",
        "tooltip_screenshot": "화면 캡처 / 스크린샷 (F8)",
        "tooltip_maximize": "창 최대화 / 복원 (비디오 더블클릭)",
        "tooltip_fullscreen": "순수 전체화면 모드 (Alt+Enter)",
        
        # List controls
        "tooltip_item_up": "위로 이동",
        "tooltip_item_down": "아래로 이동",
        "tooltip_item_delete": "삭제",

        # Labels & Buttons
        "merge_checkbox": "다중 구간 병합",
        "btn_export": "내보내기",
        "btn_start_merge": "병합 시작",
        "label_tracks": "트랙, 챕터와 태그",
        "label_segments": "선택된 자르기 구간 목록",
        "label_merge_queue": "다중 파일 병합 대기열",
        
        # Table Headers
        "col_select": "",
        "col_type": "유형",
        "col_codec": "코덱",
        "col_channels": "오디오 채널",
        "col_copy": "항목 복사",
        "col_lang": "언어",
        "col_name": "이름",
        "col_id": "ID",
        "col_default": "기본 트랙",
        "col_forced": "Forced display",
        "type_all": "유형 전체 선택",
        "type_video": "비디오",
        "type_audio": "오디오",
        "type_sub": "자막",
        "yes": "예",
        "no": "아니오",
        "audio_mode_copy": "복사 (원본)",
        "audio_mode_eac3": "EAC3 (최대 5.1)",
        "audio_mode_ac3": "AC3 (최대 5.1)",
        "audio_mode_aac": "AAC (채널 유지)",
        "btn_track_up": "▲",
        "btn_track_down": "▼",
        "btn_track_clone_audio": "+ 변환 복제",
        "btn_track_add_audio": "+ 외부 오디오",
        "btn_track_remove": "삭제",
        "tooltip_track_up": "선택한 트랙을 위로 이동",
        "tooltip_track_down": "선택한 트랙을 아래로 이동",
        "tooltip_track_clone_audio": "원본 오디오는 유지하고 변환된 오디오 트랙을 복제 추가",
        "tooltip_track_add_audio": "외부 오디오 파일을 트랙으로 추가",
        "tooltip_track_remove": "복제 또는 외부 추가된 트랙 삭제",
        "ctx_track_clone_menu": "변환 오디오 트랙 복제 추가",
        "ctx_track_clone_eac3": "EAC3 (최대 5.1) 트랙 복제 추가",
        "ctx_track_clone_ac3": "AC3 (최대 5.1) 트랙 복제 추가",
        "ctx_track_clone_aac": "AAC (채널 유지) 트랙 복제 추가",
        "ctx_track_move_up": "위로 이동",
        "ctx_track_move_down": "아래로 이동",
        "ctx_track_set_default": "기본 트랙으로 지정",
        "ctx_track_edit_name": "이름 수정",
        "ctx_track_edit_lang": "언어 수정",
        "ctx_track_add_external_audio": "외부 오디오 파일 추가...",
        "ctx_track_remove": "추가된 트랙 삭제",
        "track_origin_clone_badge": "복제",
        "track_origin_ext_badge": "외부",
        "dialog_open_audio": "외부 오디오 파일 열기",
        "dialog_audio_add_fail_title": "오디오 트랙 추가 실패",
        "dialog_audio_add_fail_msg": "선택한 파일에서 오디오 트랙을 찾을 수 없습니다:\n{name}",
        "dialog_need_video_for_audio": "먼저 비디오 파일을 연 상태에서 외부 오디오 파일을 추가해 주세요.",
        "status_track_cloned": "변환 오디오 트랙이 복제 추가되었습니다: {name}",
        "status_external_audio_added": "외부 오디오 트랙 추가됨: {name}",
        "status_track_removed": "추가된 트랙이 삭제되었습니다.",
        "status_track_renamed": "트랙 메타데이터가 수정되었습니다.",
        
        # Context Menu
        "menu_open": "파일 열기... (Ctrl+O)",
        "menu_play_pause": "재생 / 일시정지 (Space)",
        "menu_stop": "정지 (S)",
        "menu_screenshot": "화면 캡처 (F8)",
        "menu_audio": "오디오",
        "menu_mute": "음소거",
        "menu_current_audio": "현재 재생중인 오디오: {title}",
        "menu_sub": "자막",
        "menu_open_sub": "자막 열기...",
        "menu_show_sub": "자막 보이기",
        "menu_current_sub": "현재 재생중인 자막: {title}",
        "menu_not_used": "사용 안 함",
        "menu_none": "없음",
        "menu_track_format": "트랙 {id}",
        "menu_language": "언어 (Language)",
        "menu_fullscreen": "전체 화면 (Alt+Enter)",
        "menu_normal_screen": "기본 화면 (Alt+Enter)",
        "menu_shortcuts": "단축키 안내",
        "menu_about": "정보",
        "menu_exit": "종료 (Esc)",
        
        # Segments list items
        "segment_prefix": "구간",
        "segment_active_prefix": "> 현재 활성화: {start} ~ {end}",
        "segment_unspecified": "미지정",
        
        # Status Bar Messages
        "status_ready": "준비 완료",
        "status_playing": "재생",
        "status_paused": "일시정지",
        "status_sub_show": "자막 보이기",
        "status_sub_hide": "자막 끄기",
        "status_fullscreen": "전체화면 모드",
        "status_maximized": "최대화 모드",
        "status_normal": "기본 화면으로 복귀",
        "status_file_loaded": "파일 불러옴: {name}",
        "status_files_added": "{count}개의 파일이 병합 대기열에 추가되었습니다.",
        "status_external_sub": "외부 자막 적용됨: {name}",
        "status_muted": "음소거 설정됨",
        "status_unmuted": "음소거 해제됨",
        "status_volume": "볼륨: {value}%",
        "status_step_back": "1프레임 뒤로",
        "status_step_fwd": "1프레임 앞으로",
        "status_prev_keyframe": "이전 키프레임으로 이동: {time}",
        "status_next_keyframe": "다음 키프레임으로 이동: {time}",
        "status_no_prev_keyframe": "이전 키프레임이 없습니다.",
        "status_no_next_keyframe": "다음 키프레임이 없습니다.",
        "status_prev_step_5s": "5초 뒤로 이동: {time}",
        "status_next_step_5s": "5초 앞으로 이동: {time}",
        "status_jump_video_start": "영상의 처음으로 이동: {time}",
        "status_jump_video_end": "영상의 끝으로 이동: {time}",
        "status_skip_back": "5초 뒤로",
        "status_skip_fwd": "5초 앞으로",
        "status_jump_start": "구간 시작점으로 이동: {time}",
        "status_active_cleared": "현재 임시 설정 구간이 취소/삭제 되었습니다.",
        "status_segment_deleted": "구간 {idx} 항목이 삭제되었습니다.",
        "status_start_set": "시작 지점 설정됨: {time}",
        "status_start_set_kf": "시작 지점 설정됨: {time} (키프레임)",
        "status_start_set_non_kf": "시작 지점 설정됨: {time} (무손실 시작 키프레임: {kf_time})",
        "status_segment_saved": "구간 임시 저장됨: {start} ~ {end}",
        "status_all_cleared": "전체 자르기 구간이 초기화되었습니다.",
        "status_inverse": "선택 영역이 반전되었습니다.",
        "status_task_complete": "작업이 완료되었습니다.",
        "status_task_failed": "작업 취소 또는 실패",
        "status_lang_changed": "언어가 변경되었습니다: {lang}",
        "status_screenshot_saved": "스크린샷이 저장되었습니다: {path}",

        # Dialogs & Prompts
        "dialog_unsupported_title": "지원하지 않는 파일",
        "dialog_unsupported_msg": "비디오 파일(.mkv, .mp4, .avi)만 열 수 있습니다.",
        "dialog_sub_fail_title": "자막 열기 실패",
        "dialog_sub_fail_msg": "자막 파일을 적용할 수 없습니다:\n{error}",
        "dialog_warn_title": "경고",
        "dialog_warn_end_before_start": "끝점은 시작점보다 뒤에 있어야 합니다.",
        "dialog_warn_same_file": "원본 파일과 동일한 경로에는 덮어쓸 수 없습니다.\n다른 파일 이름이나 확장자로 저장해 주세요.",
        "dialog_diff_ext_title": "경고: 확장자 불일치",
        "dialog_diff_ext_msg": "병합하려는 파일들의 확장자가 서로 다릅니다.\n이 경우 병합된 영상이 재생되지 않거나 파일이 손상될 수 있습니다.\n\n강제로 병합을 진행하시겠습니까?",
        "dialog_btn_force_merge": "강제 병합",
        "dialog_btn_cancel": "병합 취소",
        "dialog_export_fail_title": "실패",
        "dialog_pgs_warn_title": "자막 형식 경고",
        "dialog_pgs_warn_msg": "선택한 자막(PGS/이미지 자막)은 텍스트가 아닌 이미지 형식의 자막입니다.\n.srt/.ass 텍스트 자막으로 직접 내보낼 수 없습니다.\n.sup 또는 .mks 확장자로 저장해 주세요.",
        "dialog_mp4_audio_title": "MP4 / TV 오디오 호환성 안내",
        "dialog_mp4_audio_msg": "MP4 또는 TV 재생과 호환되지 않는 오디오 코덱({codecs})이 '복사 (원본)'으로 설정되어 있습니다.\n영상은 무손실 그대로 유지하면서 오디오만 변환하여 내보내시겠습니까?",
        "dialog_btn_conv_eac3": "EAC3 변환 (5.1)",
        "dialog_btn_conv_ac3": "AC3 변환 (5.1)",
        "dialog_btn_conv_aac": "AAC 변환 (채널 유지)",
        "dialog_btn_keep_copy": "원본 복사 유지",
        "dialog_open_sub": "자막 파일 열기",
        "dialog_save_file": "저장할 파일 선택",
        "dialog_save_merge": "병합 파일 저장",
        "dialog_export_progress_title": "내보내기 진행 상황",
        "dialog_preparing": "작업을 준비 중...",
        "dialog_cancel": "취소",
        "dialog_done_title": "완료",
        
        # Worker Tasks
        "task_export_sub": "자막 내보내기 중...",
        "task_export_part": "구간 내보내기 중... ({curr}/{total})",
        "task_merge_parts": "조각 파일 묶음 병합 중...",
        "task_merge_multi": "다중 파일 병합 중...",
        
        # File Filters
        "filter_video_files": "비디오 파일",
        "filter_sub_files": "자막 파일",
        "filter_audio_files": "오디오 파일",
        "filter_all_files": "모든 파일",
        
        # Shortcuts Guide HTML
        "shortcuts_title": "단축키 안내",
        "shortcuts_html": (
            "<b>단축키 목록</b><br><br>"
            "<b>Space</b> : 재생 / 일시정지<br>"
            "<b>Esc</b> : 정지 / 영상 닫기 / 전체화면 해제<br>"
            "<b>← / →</b> : 이전 / 다음 키프레임 이동<br>"
            "<b>Shift + ← / →</b> : 5초 이동<br>"
            "<b>D / F</b> : 1프레임 이동<br>"
            "<b>[ / ]</b> : 시작점 / 끝점 설정<br>"
            "<b>, / .</b> : 시작점 / 끝점으로 이동<br>"
            "<b>M</b> : 음소거 토글<br>"
            "<b>위/아래 방향키</b> : 볼륨 조절<br>"
            "<b>Alt+Enter</b> : 전체화면 전환<br>"
            "<b>Ctrl+O</b> : 파일 열기<br>"
            "<b>F8</b> : 화면 캡처 (스크린샷)<br>"
        ),
        # Extra Type Menu & Mode Strings
        "menu_type_all": "유형 전체 선택",
        "menu_type_vid": "비디오만 선택",
        "menu_type_aud": "오디오만 선택",
        "menu_type_sub": "자막만 선택",
        "status_error": "오류 발생",
        "label_segments_merge_disabled": " (병합 모드 - 구간 설정 불가)",
        "multi_merge_title_idx": "Lossless Video Player Editor v1.0 - 다중 파일 미리보기 ({curr}/{total})",
        "filter_merge_media": "미디어 파일",
        "task_cancelled_user": "사용자에 의해 취소됨",
        "task_all_complete": "모든 작업 완료",
        "about_title": "프로그램 정보",
        "about_version": "버전: 1.0",
        "about_release_date": "릴리즈 날짜: 2026-10-04",
        "about_desc": "FFmpeg 및 libmpv 기반의 빠르고 정밀한 무손실 비디오 재생 및 편집기",
        "btn_close": "확인",
    },
    
    "en": {
        # App Title
        "app_title": "Lossless Video Player Editor v1.0",
        "app_title_file": "Lossless Video Player Editor v1.0 - {name}",
        "multi_merge_title": "Lossless Video Player Editor v1.0 - Multi-File Merge Mode",
        
        # Tooltips - Playback controls
        "tooltip_pre_frame": "1 frame backward (D)",
        "tooltip_rewind": "Previous keyframe (←)",
        "tooltip_play": "Play (Space)",
        "tooltip_pause": "Pause (Space)",
        "tooltip_play_or_open": "Play / Open file if empty (Space)",
        "tooltip_stop": "Stop & Clear (Esc)",
        "tooltip_fast_forward": "Next keyframe (→)",
        "tooltip_next_frame": "1 frame forward (F)",
        "tooltip_open": "Open File (Ctrl+O)",
        "tooltip_mute": "Toggle Mute (M)",
        "tooltip_unmute": "Unmute (M)",
        
        # Tooltips - Cut controls
        "tooltip_set_start": "Set Start Mark ([)",
        "tooltip_set_end": "Set End Mark (])",
        "tooltip_jump_start": "Jump to Start Mark (,)",
        "tooltip_jump_end": "Jump to End Mark (.)",
        "tooltip_inverse": "Invert Selection",
        "tooltip_clear": "Clear Selection",
        "tooltip_screenshot": "Capture Screenshot (F8)",
        "tooltip_maximize": "Maximize / Restore (Double-click video)",
        "tooltip_fullscreen": "Borderless Fullscreen (Alt+Enter)",
        
        # List controls
        "tooltip_item_up": "Move Up",
        "tooltip_item_down": "Move Down",
        "tooltip_item_delete": "Delete",

        # Labels & Buttons
        "merge_checkbox": "Merge Segments",
        "btn_export": "Export",
        "btn_start_merge": "Merge",
        "label_tracks": "Tracks, Chapters & Tags",
        "label_segments": "Cut Segments List",
        "label_merge_queue": "Multi-File Merge Queue",
        
        # Table Headers
        "col_select": "",
        "col_type": "Type",
        "col_codec": "Codec",
        "col_channels": "Audio Channels",
        "col_copy": "Copy",
        "col_lang": "Language",
        "col_name": "Name",
        "col_id": "ID",
        "col_default": "Default Track",
        "col_forced": "Forced Display",
        "type_all": "Select All Types",
        "type_video": "Video",
        "type_audio": "Audio",
        "type_sub": "Subtitle",
        "yes": "Yes",
        "no": "No",
        "audio_mode_copy": "Copy (Original)",
        "audio_mode_eac3": "EAC3 (Max 5.1)",
        "audio_mode_ac3": "AC3 (Max 5.1)",
        "audio_mode_aac": "AAC (Keep Ch)",
        "btn_track_up": "▲",
        "btn_track_down": "▼",
        "btn_track_clone_audio": "+ Clone Audio",
        "btn_track_add_audio": "+ Add Audio",
        "btn_track_remove": "Remove",
        "tooltip_track_up": "Move selected track up",
        "tooltip_track_down": "Move selected track down",
        "tooltip_track_clone_audio": "Keep original audio and clone a converted audio track",
        "tooltip_track_add_audio": "Add an external audio file as a track",
        "tooltip_track_remove": "Remove cloned or external track",
        "ctx_track_clone_menu": "Clone Converted Audio Track",
        "ctx_track_clone_eac3": "Add Cloned EAC3 (Max 5.1) Track",
        "ctx_track_clone_ac3": "Add Cloned AC3 (Max 5.1) Track",
        "ctx_track_clone_aac": "Add Cloned AAC (Keep Ch) Track",
        "ctx_track_move_up": "Move Up",
        "ctx_track_move_down": "Move Down",
        "ctx_track_set_default": "Set as Default Track",
        "ctx_track_edit_name": "Edit Name",
        "ctx_track_edit_lang": "Edit Language",
        "ctx_track_add_external_audio": "Add External Audio File...",
        "ctx_track_remove": "Remove Added Track",
        "track_origin_clone_badge": "Clone",
        "track_origin_ext_badge": "Ext",
        "dialog_open_audio": "Open External Audio File",
        "dialog_audio_add_fail_title": "Failed to Add Audio",
        "dialog_audio_add_fail_msg": "No audio streams were found in the selected file:\n{name}",
        "dialog_need_video_for_audio": "Please open a video file first before adding external audio files.",
        "status_track_cloned": "Added cloned converted audio track: {name}",
        "status_external_audio_added": "Added external audio track: {name}",
        "status_track_removed": "Removed added track.",
        "status_track_renamed": "Updated track metadata.",
        
        # Context Menu
        "menu_open": "Open File... (Ctrl+O)",
        "menu_play_pause": "Play / Pause (Space)",
        "menu_stop": "Stop (S)",
        "menu_screenshot": "Capture Screenshot (F8)",
        "menu_audio": "Audio",
        "menu_mute": "Mute",
        "menu_current_audio": "Currently Playing Audio: {title}",
        "menu_sub": "Subtitles",
        "menu_open_sub": "Open External Subtitle...",
        "menu_show_sub": "Show Subtitles",
        "menu_current_sub": "Currently Playing Subtitle: {title}",
        "menu_not_used": "Disabled",
        "menu_none": "None",
        "menu_track_format": "Track {id}",
        "menu_language": "Language (언어)",
        "menu_fullscreen": "Fullscreen (Alt+Enter)",
        "menu_normal_screen": "Normal Window (Alt+Enter)",
        "menu_shortcuts": "Keyboard Shortcuts",
        "menu_about": "About",
        "menu_exit": "Exit (Esc)",
        
        # Segments list items
        "segment_prefix": "Segment",
        "segment_active_prefix": "> Active: {start} ~ {end}",
        "segment_unspecified": "Unspecified",
        
        # Status Bar Messages
        "status_ready": "Ready",
        "status_playing": "Playing",
        "status_paused": "Paused",
        "status_sub_show": "Subtitles Enabled",
        "status_sub_hide": "Subtitles Disabled",
        "status_fullscreen": "Fullscreen Mode",
        "status_maximized": "Maximized Mode",
        "status_normal": "Restored Normal Window",
        "status_file_loaded": "Loaded file: {name}",
        "status_files_added": "{count} file(s) added to merge queue.",
        "status_external_sub": "External subtitle loaded: {name}",
        "status_muted": "Muted",
        "status_unmuted": "Unmuted",
        "status_volume": "Volume: {value}%",
        "status_step_back": "1 frame backward",
        "status_step_fwd": "1 frame forward",
        "status_prev_keyframe": "Jumped to previous keyframe: {time}",
        "status_next_keyframe": "Jumped to next keyframe: {time}",
        "status_no_prev_keyframe": "No previous keyframe found.",
        "status_no_next_keyframe": "No next keyframe found.",
        "status_prev_step_5s": "Seeked 5s backward: {time}",
        "status_next_step_5s": "Seeked 5s forward: {time}",
        "status_jump_video_start": "Jumped to start of video: {time}",
        "status_jump_video_end": "Jumped to end of video: {time}",
        "status_skip_back": "5 seconds backward",
        "status_skip_fwd": "5 seconds forward",
        "status_jump_start": "Jumped to segment start: {time}",
        "status_active_cleared": "Current active mark cancelled.",
        "status_segment_deleted": "Segment {idx} removed.",
        "status_start_set": "Start point set: {time}",
        "status_start_set_kf": "Start point set: {time} (Keyframe)",
        "status_start_set_non_kf": "Start point set: {time} (Lossless cut starts at keyframe: {kf_time})",
        "status_segment_saved": "Segment added: {start} ~ {end}",
        "status_all_cleared": "All segments cleared.",
        "status_inverse": "Selection inverted.",
        "status_task_complete": "Operation completed successfully.",
        "status_task_failed": "Operation cancelled or failed.",
        "status_lang_changed": "Language changed: {lang}",
        "status_screenshot_saved": "Screenshot saved: {path}",

        # Dialogs & Prompts
        "dialog_unsupported_title": "Unsupported File",
        "dialog_unsupported_msg": "Only video files (.mkv, .mp4, .avi) are supported.",
        "dialog_sub_fail_title": "Subtitle Load Failed",
        "dialog_sub_fail_msg": "Could not apply subtitle file:\n{error}",
        "dialog_warn_title": "Warning",
        "dialog_warn_end_before_start": "End point must be later than start point.",
        "dialog_warn_same_file": "Cannot overwrite the original input file.\nPlease save with a different filename or extension.",
        "dialog_diff_ext_title": "Warning: Extension Mismatch",
        "dialog_diff_ext_msg": "The files to merge have different extensions.\nPlayback may fail or files may become corrupted.\n\nDo you want to proceed anyway?",
        "dialog_btn_force_merge": "Force Merge",
        "dialog_btn_cancel": "Cancel",
        "dialog_export_fail_title": "Failed",
        "dialog_pgs_warn_title": "Subtitle Format Warning",
        "dialog_pgs_warn_msg": "Selected subtitle track is bitmap-based (PGS/VobSub).\nIt cannot be exported directly to text (.srt/.ass).\nPlease export as .sup or .mks format.",
        "dialog_mp4_audio_title": "MP4 / TV Audio Compatibility",
        "dialog_mp4_audio_msg": "Selected audio track(s) use codec(s) ({codecs}) incompatible with standard MP4/TV playback while set to 'Copy (Original)'.\nConvert audio for compatibility while keeping video lossless?",
        "dialog_btn_conv_eac3": "Convert to EAC3 (5.1)",
        "dialog_btn_conv_ac3": "Convert to AC3 (5.1)",
        "dialog_btn_conv_aac": "Convert to AAC (Keep Ch)",
        "dialog_btn_keep_copy": "Keep Original Copy",
        "dialog_open_sub": "Open Subtitle File",
        "dialog_save_file": "Save Output File",
        "dialog_save_merge": "Save Merged File",
        "dialog_export_progress_title": "Export Progress",
        "dialog_preparing": "Preparing task...",
        "dialog_cancel": "Cancel",
        "dialog_done_title": "Done",
        
        # Worker Tasks
        "task_export_sub": "Exporting subtitle...",
        "task_export_part": "Exporting segment... ({curr}/{total})",
        "task_merge_parts": "Concatenating segments...",
        "task_merge_multi": "Merging multiple files...",
        
        # File Filters
        "filter_video_files": "Video Files",
        "filter_sub_files": "Subtitle Files",
        "filter_audio_files": "Audio Files",
        "filter_all_files": "All Files",
        
        # Shortcuts Guide HTML
        "shortcuts_title": "Keyboard Shortcuts Guide",
        "shortcuts_html": (
            "<b>Keyboard Shortcuts</b><br><br>"
            "<b>Space</b> : Play / Pause<br>"
            "<b>Esc</b> : Stop / Close file / Exit Fullscreen<br>"
            "<b>← / →</b> : Jump to previous / next keyframe<br>"
            "<b>Shift + ← / →</b> : Seek 5 seconds backward / forward<br>"
            "<b>D / F</b> : Step 1 frame backward / forward<br>"
            "<b>[ / ]</b> : Set Start mark / End mark<br>"
            "<b>, / .</b> : Jump to Start / End mark<br>"
            "<b>M</b> : Toggle Mute<br>"
            "<b>Up / Down Arrow</b> : Volume Up / Down<br>"
            "<b>Alt+Enter</b> : Toggle Fullscreen<br>"
            "<b>Ctrl+O</b> : Open file<br>"
            "<b>F8</b> : Capture Screenshot<br>"
        ),
        # Extra Type Menu & Mode Strings
        "menu_type_all": "Select All Types",
        "menu_type_vid": "Select Videos Only",
        "menu_type_aud": "Select Audio Only",
        "menu_type_sub": "Select Subtitles Only",
        "status_error": "Error occurred",
        "label_segments_merge_disabled": " (Merge Mode - Segment Setting Disabled)",
        "multi_merge_title_idx": "Lossless Video Player Editor v1.0 - Multi-File Preview ({curr}/{total})",
        "filter_merge_media": "Media Files",
        "task_cancelled_user": "Cancelled by user",
        "task_all_complete": "All tasks completed",
        "about_title": "About Lossless Video Player Editor",
        "about_version": "Version: 1.0",
        "about_release_date": "Release Date: 2026-10-04",
        "about_desc": "Fast and precise lossless video player & editor powered by FFmpeg and libmpv.",
        "btn_close": "OK",
    },
    
    "ja": {
        # App Title
        "app_title": "Lossless Video Player Editor v1.0",
        "app_title_file": "Lossless Video Player Editor v1.0 - {name}",
        "multi_merge_title": "Lossless Video Player Editor v1.0 - 複数ファイル結合モード",
        
        # Tooltips - Playback controls
        "tooltip_pre_frame": "1フレーム戻る (D)",
        "tooltip_rewind": "前のキーフレーム (←)",
        "tooltip_play": "再生 (Space)",
        "tooltip_pause": "一時停止 (Space)",
        "tooltip_play_or_open": "再生 / 停止時は開く (Space)",
        "tooltip_stop": "停止およびリセット (Esc)",
        "tooltip_fast_forward": "次のキーフレーム (→)",
        "tooltip_next_frame": "1フレーム進む (F)",
        "tooltip_open": "ファイルを開く (Ctrl+O)",
        "tooltip_mute": "消音切替 (M)",
        "tooltip_unmute": "消音解除 (M)",
        
        # Tooltips - Cut controls
        "tooltip_set_start": "開始点設定 ([)",
        "tooltip_set_end": "終了点設定 (])",
        "tooltip_jump_start": "開始点へ移動 (,)",
        "tooltip_jump_end": "終了点へ移動 (.)",
        "tooltip_inverse": "選択範囲の反転",
        "tooltip_clear": "選択解除",
        "tooltip_screenshot": "スクリーンショット保存 (F8)",
        "tooltip_maximize": "最大化 / 元に戻す (ダブルクリック)",
        "tooltip_fullscreen": "全画面表示 (Alt+Enter)",
        
        # List controls
        "tooltip_item_up": "上へ移動",
        "tooltip_item_down": "下へ移動",
        "tooltip_item_delete": "削除",

        # Labels & Buttons
        "merge_checkbox": "複数区間の結合",
        "btn_export": "出力",
        "btn_start_merge": "結合開始",
        "label_tracks": "トラック・チャプター・タグ",
        "label_segments": "切り出し区間リスト",
        "label_merge_queue": "ファイル結合キュー",
        
        # Table Headers
        "col_select": "",
        "col_type": "種類",
        "col_codec": "コーデック",
        "col_channels": "音声チャンネル",
        "col_copy": "コピー",
        "col_lang": "言語",
        "col_name": "名称",
        "col_id": "ID",
        "col_default": "デフォルト",
        "col_forced": "強制表示",
        "type_all": "すべての種類を選択",
        "type_video": "映像",
        "type_audio": "音声",
        "type_sub": "字幕",
        "yes": "はい",
        "no": "いいえ",
        "audio_mode_copy": "コピー (元データ)",
        "audio_mode_eac3": "EAC3 (最大5.1ch)",
        "audio_mode_ac3": "AC3 (最大5.1ch)",
        "audio_mode_aac": "AAC (ch維持)",
        "btn_track_up": "▲",
        "btn_track_down": "▼",
        "btn_track_clone_audio": "+ 変換複製",
        "btn_track_add_audio": "+ 外部音声",
        "btn_track_remove": "削除",
        "tooltip_track_up": "選択したトラックを上へ移動",
        "tooltip_track_down": "選択したトラックを下へ移動",
        "tooltip_track_clone_audio": "元音声を保持したまま変換音声トラックを複製追加",
        "tooltip_track_add_audio": "外部音声ファイルをトラックとして追加",
        "tooltip_track_remove": "複製・外部追加したトラックを削除",
        "ctx_track_clone_menu": "変換音声トラックを複製追加",
        "ctx_track_clone_eac3": "EAC3 (最大5.1ch) トラックを複製追加",
        "ctx_track_clone_ac3": "AC3 (最大5.1ch) トラックを複製追加",
        "ctx_track_clone_aac": "AAC (ch維持) トラックを複製追加",
        "ctx_track_move_up": "上へ移動",
        "ctx_track_move_down": "下へ移動",
        "ctx_track_set_default": "デフォルトトラックに設定",
        "ctx_track_edit_name": "名称を編集",
        "ctx_track_edit_lang": "言語を編集",
        "ctx_track_add_external_audio": "外部音声ファイルを追加...",
        "ctx_track_remove": "追加トラックを削除",
        "track_origin_clone_badge": "複製",
        "track_origin_ext_badge": "外部",
        "dialog_open_audio": "外部音声ファイルを開く",
        "dialog_audio_add_fail_title": "音声トラック追加失敗",
        "dialog_audio_add_fail_msg": "選択したファイルに音声トラックが見つかりません:\n{name}",
        "dialog_need_video_for_audio": "先に動画ファイルを開いた状態で外部音声ファイルを追加してください。",
        "status_track_cloned": "変換音声トラックを複製追加しました: {name}",
        "status_external_audio_added": "外部音声トラックを追加しました: {name}",
        "status_track_removed": "追加トラックを削除しました。",
        "status_track_renamed": "トラックのメタデータを更新しました。",
        
        # Context Menu
        "menu_open": "ファイルを開く... (Ctrl+O)",
        "menu_play_pause": "再生 / 一時停止 (Space)",
        "menu_stop": "停止 (S)",
        "menu_screenshot": "スクリーンショット (F8)",
        "menu_audio": "音声",
        "menu_mute": "消音",
        "menu_current_audio": "再生中の音声: {title}",
        "menu_sub": "字幕",
        "menu_open_sub": "字幕ファイルを開く...",
        "menu_show_sub": "字幕を表示",
        "menu_current_sub": "再生中の字幕: {title}",
        "menu_not_used": "無効",
        "menu_none": "なし",
        "menu_track_format": "トラック {id}",
        "menu_language": "言語 (Language)",
        "menu_fullscreen": "全画面表示 (Alt+Enter)",
        "menu_normal_screen": "通常ウィンドウ (Alt+Enter)",
        "menu_shortcuts": "ショートカット案内",
        "menu_about": "情報",
        "menu_exit": "終了 (Esc)",
        
        # Segments list items
        "segment_prefix": "区間",
        "segment_active_prefix": "> 現在選択中: {start} ~ {end}",
        "segment_unspecified": "未指定",
        
        # Status Bar Messages
        "status_ready": "準備完了",
        "status_playing": "再生中",
        "status_paused": "一時停止",
        "status_sub_show": "字幕表示",
        "status_sub_hide": "字幕非表示",
        "status_fullscreen": "全画面モード",
        "status_maximized": "最大化モード",
        "status_normal": "標準ウィンドウに戻りました",
        "status_file_loaded": "ファイルを読み込みました: {name}",
        "status_files_added": "{count}個のファイルを結合キューに追加しました。",
        "status_external_sub": "外部字幕を適用しました: {name}",
        "status_muted": "消音設定",
        "status_unmuted": "消音解除",
        "status_volume": "音量: {value}%",
        "status_step_back": "1フレーム戻る",
        "status_step_fwd": "1フレーム進む",
        "status_prev_keyframe": "前のキーフレームへ移動: {time}",
        "status_next_keyframe": "次のキーフレームへ移動: {time}",
        "status_no_prev_keyframe": "前のキーフレームがありません。",
        "status_no_next_keyframe": "次のキーフレームがありません。",
        "status_prev_step_5s": "5秒戻る: {time}",
        "status_next_step_5s": "5秒進む: {time}",
        "status_jump_video_start": "動画の先頭へ移動: {time}",
        "status_jump_video_end": "動画の末尾へ移動: {time}",
        "status_skip_back": "5秒戻る",
        "status_skip_fwd": "5秒進む",
        "status_jump_start": "開始位置へ移動: {time}",
        "status_active_cleared": "現在の選択マークを解除しました。",
        "status_segment_deleted": "区間 {idx} を削除しました。",
        "status_start_set": "開始点を設定: {time}",
        "status_start_set_kf": "開始点を設定: {time}（キーフレーム）",
        "status_start_set_non_kf": "開始点を設定: {time}（無劣化開始キーフレーム: {kf_time}）",
        "status_segment_saved": "区間を追加保存: {start} ~ {end}",
        "status_all_cleared": "全区間をリセットしました。",
        "status_inverse": "選択範囲を反転しました。",
        "status_task_complete": "処理が完了しました。",
        "status_task_failed": "処理が中止または失敗しました。",
        "status_lang_changed": "言語を変更しました: {lang}",
        "status_screenshot_saved": "スクリーンショットを保存しました: {path}",

        # Dialogs & Prompts
        "dialog_unsupported_title": "非対応ファイル",
        "dialog_unsupported_msg": "動画ファイル(.mkv, .mp4, .avi)のみ対応しています。",
        "dialog_sub_fail_title": "字幕読み込み失敗",
        "dialog_sub_fail_msg": "字幕ファイルを適用できませんでした:\n{error}",
        "dialog_warn_title": "警告",
        "dialog_warn_end_before_start": "終了点は開始点より後に設定してください。",
        "dialog_warn_same_file": "元のファイルと同じパスには上書きできません。\n別のファイル名または拡張子で保存してください。",
        "dialog_diff_ext_title": "警告: 拡張子の不一致",
        "dialog_diff_ext_msg": "結合するファイルの拡張子が一致していません。\n結合後に再生できないか破損する恐れがあります。\n\n処理を続行しますか？",
        "dialog_btn_force_merge": "強制結合",
        "dialog_btn_cancel": "キャンセル",
        "dialog_export_fail_title": "失敗",
        "dialog_pgs_warn_title": "字幕形式の警告",
        "dialog_pgs_warn_msg": "選択した字幕(PGS/画像字幕)はテキスト形式ではありません。\n.srt/.ass などのテキスト字幕に直接変換することはできません。\n.sup または .mks 形式で保存してください。",
        "dialog_mp4_audio_title": "MP4 / TV 音声互換性の案内",
        "dialog_mp4_audio_msg": "MP4またはTV再生に非対応の音声コーデック({codecs})が「コピー」に設定されています。\n映像は無劣化のまま、音声のみ変換して出力しますか？",
        "dialog_btn_conv_eac3": "EAC3に変換 (5.1ch)",
        "dialog_btn_conv_ac3": "AC3に変換 (5.1ch)",
        "dialog_btn_conv_aac": "AACに変換 (ch維持)",
        "dialog_btn_keep_copy": "コピーのまま続行",
        "dialog_open_sub": "字幕ファイルを開く",
        "dialog_save_file": "保存先ファイルを選択",
        "dialog_save_merge": "結合ファイルの保存先",
        "dialog_export_progress_title": "出力の進行状況",
        "dialog_preparing": "準備中...",
        "dialog_cancel": "キャンセル",
        "dialog_done_title": "完了",
        
        # Worker Tasks
        "task_export_sub": "字幕を出力中...",
        "task_export_part": "区間を出力中... ({curr}/{total})",
        "task_merge_parts": "区間クリップを結合中...",
        "task_merge_multi": "複数ファイルを結合中...",
        
        # File Filters
        "filter_video_files": "動画ファイル",
        "filter_sub_files": "字幕ファイル",
        "filter_audio_files": "音声ファイル",
        "filter_all_files": "すべてのファイル",
        
        # Shortcuts Guide HTML
        "shortcuts_title": "ショートカットキー案内",
        "shortcuts_html": (
            "<b>ショートカットキー一覧</b><br><br>"
            "<b>Space</b> : 再生 / 一時停止<br>"
            "<b>Esc</b> : 停止 / 動画を閉じる / 全画面解除<br>"
            "<b>← / →</b> : 前 / 次のキーフレームへ移動<br>"
            "<b>Shift + ← / →</b> : 5秒 戻る / 進む<br>"
            "<b>D / F</b> : 1フレーム 戻る / 進む<br>"
            "<b>[ / ]</b> : 開始点 / 終了点の設定<br>"
            "<b>, / .</b> : 開始点 / 終了点へ移動<br>"
            "<b>M</b> : 消音切替<br>"
            "<b>↑ / ↓</b> : 音量調整<br>"
            "<b>Alt+Enter</b> : 全画面切替<br>"
            "<b>Ctrl+O</b> : ファイルを開く<br>"
            "<b>F8</b> : スクリーンショット保存<br>"
        ),
        # Extra Type Menu & Mode Strings
        "menu_type_all": "すべての種類を選択",
        "menu_type_vid": "動画のみ選択",
        "menu_type_aud": "音声のみ選択",
        "menu_type_sub": "字幕のみ選択",
        "status_error": "エラーが発生しました",
        "label_segments_merge_disabled": "（結合モード - 区間設定不可）",
        "multi_merge_title_idx": "Lossless Video Player Editor v1.0 - 複数ファイルプレビュー ({curr}/{total})",
        "filter_merge_media": "メディアファイル",
        "task_cancelled_user": "ユーザーによってキャンセルされました",
        "task_all_complete": "すべてのタスクが完了しました",
        "about_title": "プログラム情報",
        "about_version": "バージョン: 1.0",
        "about_release_date": "リリース日: 2026-10-04",
        "about_desc": "FFmpegおよびlibmpvを基盤とした高速・精密な無劣化動画再生・編集エディタ",
        "btn_close": "OK",
    },
    
    "zh": {
        # App Title
        "app_title": "Lossless Video Player Editor v1.0",
        "app_title_file": "Lossless Video Player Editor v1.0 - {name}",
        "multi_merge_title": "Lossless Video Player Editor v1.0 - 多文件合并模式",
        
        # Tooltips - Playback controls
        "tooltip_pre_frame": "后退1帧 (D)",
        "tooltip_rewind": "上一关键帧 (←)",
        "tooltip_play": "播放 (Space)",
        "tooltip_pause": "暂停 (Space)",
        "tooltip_play_or_open": "播放 / 未打开文件时打开 (Space)",
        "tooltip_stop": "停止并重置 (Esc)",
        "tooltip_fast_forward": "下一关键帧 (→)",
        "tooltip_next_frame": "前进1帧 (F)",
        "tooltip_open": "打开文件 (Ctrl+O)",
        "tooltip_mute": "静音切换 (M)",
        "tooltip_unmute": "取消静音 (M)",
        
        # Tooltips - Cut controls
        "tooltip_set_start": "设为起点 ([)",
        "tooltip_set_end": "设为终点 (])",
        "tooltip_jump_start": "跳到起点 (,)",
        "tooltip_jump_end": "跳到终点 (.)",
        "tooltip_inverse": "反向选择",
        "tooltip_clear": "清除选择",
        "tooltip_screenshot": "屏幕截图保存 (F8)",
        "tooltip_maximize": "窗口最大化 / 还原 (双击画面)",
        "tooltip_fullscreen": "纯全屏模式 (Alt+Enter)",
        
        # List controls
        "tooltip_item_up": "上移",
        "tooltip_item_down": "下移",
        "tooltip_item_delete": "删除",

        # Labels & Buttons
        "merge_checkbox": "多片段合并",
        "btn_export": "导出",
        "btn_start_merge": "开始合并",
        "label_tracks": "轨道、章节与标签",
        "label_segments": "裁剪片段列表",
        "label_merge_queue": "多文件合并队列",
        
        # Table Headers
        "col_select": "",
        "col_type": "类型",
        "col_codec": "编解码器",
        "col_channels": "音频声道",
        "col_copy": "复制",
        "col_lang": "语言",
        "col_name": "名称",
        "col_id": "ID",
        "col_default": "默认轨道",
        "col_forced": "强制显示",
        "type_all": "全选类型",
        "type_video": "视频",
        "type_audio": "音频",
        "type_sub": "字幕",
        "yes": "是",
        "no": "否",
        "audio_mode_copy": "复制 (原始)",
        "audio_mode_eac3": "EAC3 (最高5.1)",
        "audio_mode_ac3": "AC3 (最高5.1)",
        "audio_mode_aac": "AAC (保留声道)",
        "btn_track_up": "▲",
        "btn_track_down": "▼",
        "btn_track_clone_audio": "+ 复制转换",
        "btn_track_add_audio": "+ 添加音频",
        "btn_track_remove": "移除",
        "tooltip_track_up": "上移所选轨道",
        "tooltip_track_down": "下移所选轨道",
        "tooltip_track_clone_audio": "保留原音频并复制添加转换后的音频轨道",
        "tooltip_track_add_audio": "将外部音频文件添加为轨道",
        "tooltip_track_remove": "移除复制或外部添加的轨道",
        "ctx_track_clone_menu": "复制添加转换音频轨道",
        "ctx_track_clone_eac3": "添加 EAC3 (最高5.1) 副本轨道",
        "ctx_track_clone_ac3": "添加 AC3 (最高5.1) 副本轨道",
        "ctx_track_clone_aac": "添加 AAC (保留声道) 副本轨道",
        "ctx_track_move_up": "上移",
        "ctx_track_move_down": "下移",
        "ctx_track_set_default": "设为默认轨道",
        "ctx_track_edit_name": "编辑名称",
        "ctx_track_edit_lang": "编辑语言",
        "ctx_track_add_external_audio": "添加外部音频文件...",
        "ctx_track_remove": "移除已添加的轨道",
        "track_origin_clone_badge": "副本",
        "track_origin_ext_badge": "外部",
        "dialog_open_audio": "打开外部音频文件",
        "dialog_audio_add_fail_title": "添加音频轨道失败",
        "dialog_audio_add_fail_msg": "所选文件中未找到音频轨道:\n{name}",
        "dialog_need_video_for_audio": "请先打开视频文件后再添加外部音频文件。",
        "status_track_cloned": "已复制添加转换音频轨道: {name}",
        "status_external_audio_added": "已添加外部音频轨道: {name}",
        "status_track_removed": "已移除添加的轨道。",
        "status_track_renamed": "轨道元数据已更新。",
        
        # Context Menu
        "menu_open": "打开文件... (Ctrl+O)",
        "menu_play_pause": "播放 / 暂停 (Space)",
        "menu_stop": "停止 (S)",
        "menu_screenshot": "屏幕截图 (F8)",
        "menu_audio": "音频",
        "menu_mute": "静音",
        "menu_current_audio": "正在播放音频: {title}",
        "menu_sub": "字幕",
        "menu_open_sub": "打开外挂字幕...",
        "menu_show_sub": "显示字幕",
        "menu_current_sub": "正在播放字幕: {title}",
        "menu_not_used": "禁用",
        "menu_none": "无",
        "menu_track_format": "轨道 {id}",
        "menu_language": "语言 (Language)",
        "menu_fullscreen": "全屏显示 (Alt+Enter)",
        "menu_normal_screen": "还原窗口 (Alt+Enter)",
        "menu_shortcuts": "快捷键说明",
        "menu_about": "关于",
        "menu_exit": "退出 (Esc)",
        
        # Segments list items
        "segment_prefix": "片段",
        "segment_active_prefix": "> 当前选中: {start} ~ {end}",
        "segment_unspecified": "未指定",
        
        # Status Bar Messages
        "status_ready": "准备就绪",
        "status_playing": "播放中",
        "status_paused": "已暂停",
        "status_sub_show": "显示字幕",
        "status_sub_hide": "关闭字幕",
        "status_fullscreen": "全屏模式",
        "status_maximized": "最大化模式",
        "status_normal": "恢复常规窗口",
        "status_file_loaded": "已载入文件: {name}",
        "status_files_added": "已将 {count} 个文件添加到合并队列。",
        "status_external_sub": "已应用外部字幕: {name}",
        "status_muted": "已静音",
        "status_unmuted": "已取消静音",
        "status_volume": "音量: {value}%",
        "status_step_back": "后退1帧",
        "status_step_fwd": "前进1帧",
        "status_prev_keyframe": "跳至上一关键帧: {time}",
        "status_next_keyframe": "跳至下一关键帧: {time}",
        "status_no_prev_keyframe": "没有上一个关键帧。",
        "status_no_next_keyframe": "没有下一个关键帧。",
        "status_prev_step_5s": "后退5秒: {time}",
        "status_next_step_5s": "前进5秒: {time}",
        "status_jump_video_start": "跳至视频开头: {time}",
        "status_jump_video_end": "跳至视频末尾: {time}",
        "status_skip_back": "后退5秒",
        "status_skip_fwd": "前进5秒",
        "status_jump_start": "移动到片段起点: {time}",
        "status_active_cleared": "已取消当前临时标记。",
        "status_segment_deleted": "片段 {idx} 已删除。",
        "status_start_set": "已设置起点: {time}",
        "status_start_set_kf": "已设置起点: {time}（关键帧）",
        "status_start_set_non_kf": "已设置起点: {time}（无损裁剪起始关键帧: {kf_time}）",
        "status_segment_saved": "已添加片段: {start} ~ {end}",
        "status_all_cleared": "已重置所有裁剪片段。",
        "status_inverse": "已反转选择区域。",
        "status_task_complete": "操作已完成。",
        "status_task_failed": "操作已取消或失败。",
        "status_lang_changed": "语言已切换: {lang}",
        "status_screenshot_saved": "屏幕截图已保存: {path}",

        # Dialogs & Prompts
        "dialog_unsupported_title": "不支持的文件",
        "dialog_unsupported_msg": "仅支持视频文件 (.mkv, .mp4, .avi)。",
        "dialog_sub_fail_title": "字幕载入失败",
        "dialog_sub_fail_msg": "无法应用字幕文件:\n{error}",
        "dialog_warn_title": "警告",
        "dialog_warn_end_before_start": "终点必须在起点之后。",
        "dialog_warn_same_file": "无法直接覆盖原文件。\n请使用其他文件名或扩展名保存。",
        "dialog_diff_ext_title": "警告: 扩展名不一致",
        "dialog_diff_ext_msg": "合并的文件扩展名不一致。\n可能导致合并后的视频无法播放或损坏。\n\n是否仍然强制合并？",
        "dialog_btn_force_merge": "强制合并",
        "dialog_btn_cancel": "取消",
        "dialog_export_fail_title": "失败",
        "dialog_pgs_warn_title": "字幕格式警告",
        "dialog_pgs_warn_msg": "所选字幕(PGS/图像字幕)非纯文本格式。\n无法直接导出为 .srt/.ass 文本字幕。\n请保存为 .sup 或 .mks 格式。",
        "dialog_mp4_audio_title": "MP4 / 电视音频兼容性提示",
        "dialog_mp4_audio_msg": "所选音频({codecs})设置为“复制 (原始)”，可能与标准 MP4 或电视播放不兼容。\n是否在保持视频无损的同时仅转换音频？",
        "dialog_btn_conv_eac3": "转换为 EAC3 (5.1)",
        "dialog_btn_conv_ac3": "转换为 AC3 (5.1)",
        "dialog_btn_conv_aac": "转换为 AAC (保留声道)",
        "dialog_btn_keep_copy": "保持原始复制",
        "dialog_open_sub": "打开字幕文件",
        "dialog_save_file": "选择保存文件",
        "dialog_save_merge": "保存合并文件",
        "dialog_export_progress_title": "导出进度",
        "dialog_preparing": "正在准备任务...",
        "dialog_cancel": "取消",
        "dialog_done_title": "完成",
        
        # Worker Tasks
        "task_export_sub": "正在导出字幕...",
        "task_export_part": "正在导出片段... ({curr}/{total})",
        "task_merge_parts": "正在合并分段文件...",
        "task_merge_multi": "正在合并多文件...",
        
        # File Filters
        "filter_video_files": "视频文件",
        "filter_sub_files": "字幕文件",
        "filter_audio_files": "音频文件",
        "filter_all_files": "所有文件",
        
        # Shortcuts Guide HTML
        "shortcuts_title": "快捷键说明",
        "shortcuts_html": (
            "<b>快捷键列表</b><br><br>"
            "<b>Space</b> : 播放 / 暂停<br>"
            "<b>Esc</b> : 停止 / 关闭文件 / 退出全屏<br>"
            "<b>← / →</b> : 跳至上一 / 下一关键帧<br>"
            "<b>Shift + ← / →</b> : 快退 / 快进 5秒<br>"
            "<b>D / F</b> : 后退 / 前进 1帧<br>"
            "<b>[ / ]</b> : 设置起点 / 终点<br>"
            "<b>, / .</b> : 跳至起点 / 终点<br>"
            "<b>M</b> : 静音切换<br>"
            "<b>上 / 下方向键</b> : 音量调节<br>"
            "<b>Alt+Enter</b> : 切换全屏<br>"
            "<b>Ctrl+O</b> : 打开文件<br>"
            "<b>F8</b> : 屏幕截图保存<br>"
        ),
        # Extra Type Menu & Mode Strings
        "menu_type_all": "选择所有类型",
        "menu_type_vid": "仅选择视频",
        "menu_type_aud": "仅选择音频",
        "menu_type_sub": "仅选择字幕",
        "status_error": "发生错误",
        "label_segments_merge_disabled": "（合并模式 - 禁用片段设置）",
        "multi_merge_title_idx": "Lossless Video Player Editor v1.0 - 多文件预览 ({curr}/{total})",
        "filter_merge_media": "媒体文件",
        "task_cancelled_user": "已被用户取消",
        "task_all_complete": "所有任务已完成",
        "about_title": "程序信息",
        "about_version": "版本: 1.0",
        "about_release_date": "发布日期: 2026-10-04",
        "about_desc": "基于 FFmpeg 与 libmpv 的快速无损视频播放与剪辑工具",
        "btn_close": "确定",
    }
}

_current_language = "ko"

def init_language():
    global _current_language
    lang = None
    # 1. Try QSettings
    try:
        settings = QSettings("LosslessVideoPlayerEditor", "LosslessVideoPlayerEditor")
        val = settings.value("language", None)
        if val is None:
            # Fallback check previous name
            old_settings = QSettings("MKVLosslessEditor", "MKVLosslessEditor")
            val = old_settings.value("language", None)
        if val is not None:
            s_val = str(val).strip()
            if s_val in SUPPORTED_LANGUAGES:
                lang = s_val
    except Exception:
        pass

    # 2. Fallback to local config file if QSettings was missing
    if not lang and os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                content = f.read().strip()
                if content in SUPPORTED_LANGUAGES:
                    lang = content
        except Exception:
            pass

    _current_language = lang if lang in SUPPORTED_LANGUAGES else "ko"
    return _current_language

def get_current_language():
    return _current_language

def set_current_language(lang_code):
    global _current_language
    if lang_code in SUPPORTED_LANGUAGES:
        _current_language = str(lang_code).strip()
        # 1. Save to QSettings and force sync
        try:
            settings = QSettings("LosslessVideoPlayerEditor", "LosslessVideoPlayerEditor")
            settings.setValue("language", _current_language)
            settings.sync()
        except Exception:
            pass
        # 2. Save to local config.ini
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                f.write(_current_language)
        except Exception:
            pass
        return True
    return False

# Initialize language on module import
init_language()

def tr(key, **kwargs):
    """
    Translates key for the current language.
    Falls back to Korean if missing in current language, or returns key if not found.
    Supports .format(**kwargs) substitutions.
    """
    lang_dict = TRANSLATIONS.get(_current_language, TRANSLATIONS["ko"])
    text = lang_dict.get(key)
    if text is None:
        text = TRANSLATIONS["ko"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except Exception:
            return text
    return text
