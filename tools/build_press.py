#!/usr/bin/env python3
"""Generate the multilingual press kit pages for genman-games.com.

Source of truth: docs/press/kit/00_Info/FFFF_Press_Info_<language>.txt
(copied from Google Drive  FFFF-Marketing/PressKit/00_Info).

Outputs (static HTML, committed to the repo):
  docs/press/index.html               English
  docs/press/<dir>/index.html         other languages
  docs/press/kit-thumbs/...           JPEG previews (needs Pillow; MP4 posters need ffmpeg)

Usage:  python tools/build_press.py [--updated YYYY-MM-DD]
Only the standard library is required; Pillow / ffmpeg are optional and only used
to (re)generate missing or outdated thumbnails.
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
PRESS = ROOT / "docs" / "press"
KIT = PRESS / "kit"
THUMBS = PRESS / "kit-thumbs"
SITE = "https://genman-games.com"

# --------------------------------------------------------------------------------------
# Languages: (code, directory under /press/, html lang, endonym, info file suffix, og locale)
LANGS = [
    ("en", "", "en", "English", "English", "en_US"),
    ("ja", "ja", "ja", "日本語", "日本語", "ja_JP"),
    ("zh-Hans", "zh-hans", "zh-Hans", "简体中文", "简体中文", "zh_CN"),
    ("zh-Hant", "zh-hant", "zh-Hant", "繁體中文", "繁體中文", "zh_TW"),
    ("ko", "ko", "ko", "한국어", "한국어", "ko_KR"),
    ("es", "es", "es-ES", "Español (España)", "Español (España)", "es_ES"),
    ("pt-BR", "pt-br", "pt-BR", "Português (Brasil)", "Português (Brasil)", "pt_BR"),
    ("ru", "ru", "ru", "Русский", "Русский", "ru_RU"),
    ("fr", "fr", "fr", "Français", "Français", "fr_FR"),
    ("de", "de", "de", "Deutsch", "Deutsch", "de_DE"),
]

# Press releases, newest first. Paths are relative to docs/press/releases/<slug>/.
RELEASES = [
    {
        "date": "2026-11-10",
        "slug": "2026-11-10-release-date-and-demo",
        "titles": {
            "en": "FFFF launches on Steam December 14 — free demo available now",
            "ja": "『FFFF』12月14日Steam発売／無料デモ配信中",
        },
        "files": {"en": "index.html", "ja": "ja.html"},
        "release_date_changed": True,
    },
]

CATEGORIES = [
    ("info", "00_Info"),
    ("logos", "01_Logos"),
    ("keyart", "02_KeyArts"),
    ("screens", "03_Screenshots"),
    ("clips", "04_Clips"),
]

CLIP_LABELS = {
    "FFFFLaunchPV.mp4": "Launch PV",
}

# --------------------------------------------------------------------------------------
UI = {
    "en": dict(
        pv_green="Launch PV (green blood version)",
        title="Press Kit", eyebrow="For media & creators", h1="Press kit",
        meta="Press kit for FFFF: Fatal Five Finger Fillet, a horror roguelite by Genman Games. Factsheet, press releases, logos, key art, screenshots and videos to download.",
        skip="Skip to press kit", nav_facts="Factsheet", nav_releases="Releases", nav_downloads="Downloads", nav_site="Official site",
        language="Language", updated="Last updated", contact_label="Media contact", downloads="Downloads",
        zip_all="Download everything", zip_all_desc="Logos, key art, screenshots, factsheet, videos and GIFs",
        zip_clips="Videos & GIFs only", zip_clips_desc="Launch PV (MP4) ×2, store GIFs ×3",
        zip_images="Images & info only", zip_images_desc="Logos, key art, screenshots and factsheet ({langs})",
        zip_note="ZIP files are assembled in your browser from the files on this site. Large packs can take a few minutes.",
        nojs="ZIP downloads need JavaScript. Every file can also be downloaded individually below.",
        cancel="Cancel", preparing="Preparing {name}…", progress="Downloading {name}: {loaded} / {total} ({percent}%)",
        done="Done: {name} ({total})", failed="The download failed. Please try again, or download the files individually below.",
        cancelled="Download cancelled.", files="Individual files",
        cat_info="Factsheets", cat_logos="Logos", cat_keyart="Key art & characters", cat_screens="Screenshots", cat_clips="Videos & GIFs",
        download="Download", about="About the game", releases="Press releases",
        update_note="Update: the full release date is now {date}.", video="Video", video_yt="Watch on YouTube",
        contact="Contact", languages="Supported languages", links="Links", privacy="Privacy Policy", back_top="Back to top",
        new_tab="(opens in a new tab)",
    ),
    "ja": dict(
        pv_green="ローンチPV（流血表現を緑にした版）",
        title="プレスキット", eyebrow="メディア・配信者の方へ", h1="プレスキット",
        meta="Genman Gamesのホラーローグライト『FFFF: Fatal Five Finger Fillet』のプレスキット。ファクトシート、プレスリリース、ロゴ、キーアート、スクリーンショット、動画をダウンロードできます。",
        skip="本文へスキップ", nav_facts="ファクトシート", nav_releases="リリース", nav_downloads="ダウンロード", nav_site="公式サイト",
        language="言語", updated="最終更新", contact_label="取材窓口", downloads="ダウンロード",
        zip_all="一括ダウンロード", zip_all_desc="ロゴ・キーアート・スクリーンショット・ファクトシート・動画・GIF",
        zip_clips="動画・GIFのみ", zip_clips_desc="ローンチPV（MP4）2本・ストア用GIF 3点",
        zip_images="画像・インフォのみ", zip_images_desc="ロゴ・キーアート・スクリーンショット・ファクトシート（{langs}）",
        zip_note="ZIPはこのサイト上のファイルからブラウザ内で作成します。容量が大きいため、数分かかる場合があります。",
        nojs="ZIPのダウンロードにはJavaScriptが必要です。下の一覧から個別にダウンロードすることもできます。",
        cancel="中止", preparing="{name} を準備しています…", progress="{name} をダウンロード中：{loaded} / {total}（{percent}%）",
        done="完了：{name}（{total}）", failed="ダウンロードに失敗しました。もう一度お試しいただくか、下の一覧から個別にダウンロードしてください。",
        cancelled="ダウンロードを中止しました。", files="個別ファイル",
        cat_info="ファクトシート", cat_logos="ロゴ", cat_keyart="キーアート・キャラクター", cat_screens="スクリーンショット", cat_clips="動画・GIF",
        download="ダウンロード", about="ゲーム紹介", releases="プレスリリース",
        update_note="更新：製品版の発売日は{date}に変更されました。", video="動画", video_yt="YouTubeで見る",
        contact="お問い合わせ", languages="対応言語", links="リンク", privacy="プライバシーポリシー", back_top="ページ上部へ",
        new_tab="（新しいタブで開きます）",
    ),
    "zh-Hans": dict(
        pv_green="上市宣传片（绿色血液版）",
        title="媒体资料包", eyebrow="致媒体与创作者", h1="媒体资料包",
        meta="Genman Games 恐怖轻度 Rogue 游戏《FFFF: Fatal Five Finger Fillet》媒体资料包：基本信息、新闻稿、标志、主视觉、截图与视频下载。",
        skip="跳到正文", nav_facts="基本信息", nav_releases="新闻稿", nav_downloads="下载", nav_site="官方网站",
        language="语言", updated="最后更新", contact_label="媒体联系", downloads="下载",
        zip_all="全部下载", zip_all_desc="标志、主视觉、截图、基本信息、视频与 GIF",
        zip_clips="仅视频与 GIF", zip_clips_desc="上市宣传片（MP4）2 个、商店 GIF 3 个",
        zip_images="仅图片与资料", zip_images_desc="标志、主视觉、截图、基本信息（{langs}）",
        zip_note="ZIP 文件由浏览器根据本站文件生成。文件较大，可能需要几分钟。",
        nojs="ZIP 下载需要启用 JavaScript。也可以在下方逐个下载文件。",
        cancel="取消", preparing="正在准备 {name}…", progress="正在下载 {name}：{loaded} / {total}（{percent}%）",
        done="完成：{name}（{total}）", failed="下载失败。请重试，或在下方逐个下载文件。",
        cancelled="已取消下载。", files="单个文件",
        cat_info="基本信息文档", cat_logos="标志", cat_keyart="主视觉与角色", cat_screens="截图", cat_clips="视频与 GIF",
        download="下载", about="游戏介绍", releases="新闻稿",
        update_note="更新：完整版发售日期已变更为{date}。", video="视频", video_yt="在 YouTube 观看",
        contact="联系方式", languages="支持语言", links="链接", privacy="隐私政策", back_top="返回顶部",
        new_tab="（在新标签页打开）",
    ),
    "zh-Hant": dict(
        pv_green="上市宣傳片（綠色血液版）",
        title="媒體資料包", eyebrow="致媒體與創作者", h1="媒體資料包",
        meta="Genman Games 恐怖輕度 Rogue 遊戲《FFFF: Fatal Five Finger Fillet》媒體資料包：基本資料、新聞稿、標誌、主視覺、截圖與影片下載。",
        skip="跳至正文", nav_facts="基本資料", nav_releases="新聞稿", nav_downloads="下載", nav_site="官方網站",
        language="語言", updated="最後更新", contact_label="媒體聯絡", downloads="下載",
        zip_all="全部下載", zip_all_desc="標誌、主視覺、截圖、基本資料、影片與 GIF",
        zip_clips="僅影片與 GIF", zip_clips_desc="上市宣傳影片（MP4）2 部、商店 GIF 3 個",
        zip_images="僅圖片與資料", zip_images_desc="標誌、主視覺、截圖、基本資料（{langs}）",
        zip_note="ZIP 檔案由瀏覽器依據本站檔案產生。檔案較大，可能需要幾分鐘。",
        nojs="ZIP 下載需要啟用 JavaScript。也可以在下方逐一下載檔案。",
        cancel="取消", preparing="正在準備 {name}…", progress="正在下載 {name}：{loaded} / {total}（{percent}%）",
        done="完成：{name}（{total}）", failed="下載失敗。請重試，或在下方逐一下載檔案。",
        cancelled="已取消下載。", files="個別檔案",
        cat_info="基本資料文件", cat_logos="標誌", cat_keyart="主視覺與角色", cat_screens="截圖", cat_clips="影片與 GIF",
        download="下載", about="遊戲介紹", releases="新聞稿",
        update_note="更新：完整版發售日期已變更為{date}。", video="影片", video_yt="在 YouTube 觀看",
        contact="聯絡方式", languages="支援語言", links="連結", privacy="隱私權政策", back_top="回到頂端",
        new_tab="（在新分頁開啟）",
    ),
    "ko": dict(
        pv_green="런칭 PV (녹색 피 버전)",
        title="프레스 키트", eyebrow="미디어 및 크리에이터용", h1="프레스 키트",
        meta="Genman Games의 공포 로그라이트 『FFFF: Fatal Five Finger Fillet』 프레스 키트. 기본 정보, 보도자료, 로고, 키 아트, 스크린샷, 영상을 다운로드할 수 있습니다.",
        skip="본문으로 건너뛰기", nav_facts="기본 정보", nav_releases="보도자료", nav_downloads="다운로드", nav_site="공식 사이트",
        language="언어", updated="최종 업데이트", contact_label="미디어 문의", downloads="다운로드",
        zip_all="전체 다운로드", zip_all_desc="로고, 키 아트, 스크린샷, 기본 정보, 영상, GIF",
        zip_clips="영상·GIF만", zip_clips_desc="출시 PV(MP4) 2개, 스토어 GIF 3개",
        zip_images="이미지·자료만", zip_images_desc="로고, 키 아트, 스크린샷, 기본 정보({langs})",
        zip_note="ZIP 파일은 이 사이트의 파일로 브라우저에서 생성됩니다. 용량이 커서 몇 분 정도 걸릴 수 있습니다.",
        nojs="ZIP 다운로드에는 JavaScript가 필요합니다. 아래 목록에서 파일을 개별적으로 다운로드할 수도 있습니다.",
        cancel="취소", preparing="{name} 준비 중…", progress="{name} 다운로드 중: {loaded} / {total} ({percent}%)",
        done="완료: {name} ({total})", failed="다운로드에 실패했습니다. 다시 시도하거나 아래 목록에서 개별적으로 다운로드해 주세요.",
        cancelled="다운로드를 취소했습니다.", files="개별 파일",
        cat_info="기본 정보 문서", cat_logos="로고", cat_keyart="키 아트·캐릭터", cat_screens="스크린샷", cat_clips="영상·GIF",
        download="다운로드", about="게임 소개", releases="보도자료",
        update_note="업데이트: 정식 버전 출시일이 {date}로 변경되었습니다.", video="영상", video_yt="YouTube에서 보기",
        contact="문의", languages="지원 언어", links="링크", privacy="개인정보 처리방침", back_top="맨 위로",
        new_tab="(새 탭에서 열림)",
    ),
    "es": dict(
        pv_green="Tráiler de lanzamiento (versión con sangre verde)",
        title="Kit de prensa", eyebrow="Para medios y creadores", h1="Kit de prensa",
        meta="Kit de prensa de FFFF: Fatal Five Finger Fillet, roguelite de terror de Genman Games: ficha técnica, notas de prensa, logotipos, arte, capturas y vídeos para descargar.",
        skip="Saltar al contenido", nav_facts="Ficha técnica", nav_releases="Notas de prensa", nav_downloads="Descargas", nav_site="Web oficial",
        language="Idioma", updated="Última actualización", contact_label="Contacto de prensa", downloads="Descargas",
        zip_all="Descargar todo", zip_all_desc="Logotipos, arte principal, capturas, ficha técnica, vídeos y GIF",
        zip_clips="Solo vídeos y GIF", zip_clips_desc="Tráiler de lanzamiento (MP4) ×2, GIF de la tienda ×3",
        zip_images="Solo imágenes e información", zip_images_desc="Logotipos, arte principal, capturas y ficha técnica ({langs})",
        zip_note="Los ZIP se generan en tu navegador a partir de los archivos de esta web. Los paquetes grandes pueden tardar unos minutos.",
        nojs="La descarga en ZIP requiere JavaScript. También puedes descargar cada archivo por separado más abajo.",
        cancel="Cancelar", preparing="Preparando {name}…", progress="Descargando {name}: {loaded} / {total} ({percent} %)",
        done="Completado: {name} ({total})", failed="La descarga ha fallado. Inténtalo de nuevo o descarga los archivos por separado más abajo.",
        cancelled="Descarga cancelada.", files="Archivos individuales",
        cat_info="Fichas técnicas", cat_logos="Logotipos", cat_keyart="Arte principal y personajes", cat_screens="Capturas de pantalla", cat_clips="Vídeos y GIF",
        download="Descargar", about="Sobre el juego", releases="Notas de prensa",
        update_note="Actualización: la versión completa se lanzará el {date}.", video="Vídeo", video_yt="Ver en YouTube",
        contact="Contacto", languages="Idiomas", links="Enlaces", privacy="Política de privacidad", back_top="Volver arriba",
        new_tab="(se abre en una pestaña nueva)",
    ),
    "pt-BR": dict(
        pv_green="Trailer de lançamento (versão com sangue verde)",
        title="Kit de imprensa", eyebrow="Para imprensa e criadores", h1="Kit de imprensa",
        meta="Kit de imprensa de FFFF: Fatal Five Finger Fillet, roguelite de terror da Genman Games: ficha técnica, comunicados, logotipos, artes, capturas de tela e vídeos para download.",
        skip="Pular para o conteúdo", nav_facts="Ficha técnica", nav_releases="Comunicados", nav_downloads="Downloads", nav_site="Site oficial",
        language="Idioma", updated="Última atualização", contact_label="Contato para imprensa", downloads="Downloads",
        zip_all="Baixar tudo", zip_all_desc="Logotipos, arte principal, capturas de tela, ficha técnica, vídeos e GIFs",
        zip_clips="Somente vídeos e GIFs", zip_clips_desc="Trailer de lançamento (MP4) ×2, GIFs da loja ×3",
        zip_images="Somente imagens e informações", zip_images_desc="Logotipos, arte principal, capturas de tela e ficha técnica ({langs})",
        zip_note="Os arquivos ZIP são montados no seu navegador a partir dos arquivos deste site. Pacotes grandes podem levar alguns minutos.",
        nojs="O download em ZIP requer JavaScript. Você também pode baixar cada arquivo individualmente abaixo.",
        cancel="Cancelar", preparing="Preparando {name}…", progress="Baixando {name}: {loaded} / {total} ({percent}%)",
        done="Concluído: {name} ({total})", failed="O download falhou. Tente novamente ou baixe os arquivos individualmente abaixo.",
        cancelled="Download cancelado.", files="Arquivos individuais",
        cat_info="Fichas técnicas", cat_logos="Logotipos", cat_keyart="Arte principal e personagens", cat_screens="Capturas de tela", cat_clips="Vídeos e GIFs",
        download="Baixar", about="Sobre o jogo", releases="Comunicados à imprensa",
        update_note="Atualização: a versão completa será lançada em {date}.", video="Vídeo", video_yt="Assistir no YouTube",
        contact="Contato", languages="Idiomas", links="Links", privacy="Política de Privacidade", back_top="Voltar ao topo",
        new_tab="(abre em uma nova aba)",
    ),
    "ru": dict(
        pv_green="Трейлер к релизу (версия с зелёной кровью)",
        title="Пресс-кит", eyebrow="Для прессы и авторов", h1="Пресс-кит",
        meta="Пресс-кит FFFF: Fatal Five Finger Fillet — хоррор-рогалайта от Genman Games: основные сведения, пресс-релизы, логотипы, арты, скриншоты и видео для загрузки.",
        skip="Перейти к содержимому", nav_facts="Основные сведения", nav_releases="Пресс-релизы", nav_downloads="Загрузки", nav_site="Официальный сайт",
        language="Язык", updated="Обновлено", contact_label="Контакт для прессы", downloads="Загрузки",
        zip_all="Скачать всё", zip_all_desc="Логотипы, ключевой арт, скриншоты, основные сведения, видео и GIF",
        zip_clips="Только видео и GIF", zip_clips_desc="Релизный трейлер (MP4) ×2, GIF для магазина ×3",
        zip_images="Только изображения и сведения", zip_images_desc="Логотипы, ключевой арт, скриншоты и основные сведения ({langs})",
        zip_note="ZIP-архив собирается в браузере из файлов этого сайта. Большие архивы могут загружаться несколько минут.",
        nojs="Для загрузки ZIP нужен JavaScript. Каждый файл можно скачать отдельно ниже.",
        cancel="Отмена", preparing="Подготовка {name}…", progress="Загрузка {name}: {loaded} / {total} ({percent}%)",
        done="Готово: {name} ({total})", failed="Не удалось скачать. Попробуйте ещё раз или скачайте файлы по отдельности ниже.",
        cancelled="Загрузка отменена.", files="Отдельные файлы",
        cat_info="Основные сведения", cat_logos="Логотипы", cat_keyart="Ключевой арт и персонажи", cat_screens="Скриншоты", cat_clips="Видео и GIF",
        download="Скачать", about="Об игре", releases="Пресс-релизы",
        update_note="Обновление: полная версия выйдет {date}", video="Видео", video_yt="Смотреть на YouTube",
        contact="Контакты", languages="Языки", links="Ссылки", privacy="Политика конфиденциальности", back_top="Наверх",
        new_tab="(откроется в новой вкладке)",
    ),
    "fr": dict(
        pv_green="Bande-annonce de lancement (version sang vert)",
        title="Kit presse", eyebrow="Pour la presse et les créateurs", h1="Kit presse",
        meta="Kit presse de FFFF: Fatal Five Finger Fillet, roguelite d'horreur de Genman Games : fiche technique, communiqués, logos, illustrations, captures d'écran et vidéos à télécharger.",
        skip="Aller au contenu", nav_facts="Fiche technique", nav_releases="Communiqués", nav_downloads="Téléchargements", nav_site="Site officiel",
        language="Langue", updated="Dernière mise à jour", contact_label="Contact presse", downloads="Téléchargements",
        zip_all="Tout télécharger", zip_all_desc="Logos, illustrations, captures d'écran, fiche technique, vidéos et GIF",
        zip_clips="Vidéos et GIF uniquement", zip_clips_desc="Bande-annonce de lancement (MP4) ×2, GIF de la boutique ×3",
        zip_images="Images et informations uniquement", zip_images_desc="Logos, illustrations, captures d'écran et fiche technique ({langs})",
        zip_note="Les fichiers ZIP sont assemblés dans votre navigateur à partir des fichiers de ce site. Les gros paquets peuvent prendre quelques minutes.",
        nojs="Le téléchargement en ZIP nécessite JavaScript. Chaque fichier peut aussi être téléchargé individuellement ci-dessous.",
        cancel="Annuler", preparing="Préparation de {name}…", progress="Téléchargement de {name} : {loaded} / {total} ({percent} %)",
        done="Terminé : {name} ({total})", failed="Le téléchargement a échoué. Réessayez ou téléchargez les fichiers individuellement ci-dessous.",
        cancelled="Téléchargement annulé.", files="Fichiers individuels",
        cat_info="Fiches techniques", cat_logos="Logos", cat_keyart="Illustrations et personnages", cat_screens="Captures d'écran", cat_clips="Vidéos et GIF",
        download="Télécharger", about="À propos du jeu", releases="Communiqués de presse",
        update_note="Mise à jour : la version complète sortira le {date}.", video="Vidéo", video_yt="Regarder sur YouTube",
        contact="Contact", languages="Langues", links="Liens", privacy="Politique de confidentialité", back_top="Haut de page",
        new_tab="(s'ouvre dans un nouvel onglet)",
    ),
    "de": dict(
        pv_green="Launch-Trailer (Version mit grünem Blut)",
        title="Pressekit", eyebrow="Für Presse und Creator", h1="Pressekit",
        meta="Pressekit zu FFFF: Fatal Five Finger Fillet, dem Horror-Roguelite von Genman Games: Faktenblatt, Pressemitteilungen, Logos, Key Art, Screenshots und Videos zum Download.",
        skip="Zum Inhalt springen", nav_facts="Faktenblatt", nav_releases="Pressemitteilungen", nav_downloads="Downloads", nav_site="Offizielle Website",
        language="Sprache", updated="Zuletzt aktualisiert", contact_label="Pressekontakt", downloads="Downloads",
        zip_all="Alles herunterladen", zip_all_desc="Logos, Key Art, Screenshots, Faktenblatt, Videos und GIFs",
        zip_clips="Nur Videos und GIFs", zip_clips_desc="Launch-Trailer (MP4) ×2, Store-GIFs ×3",
        zip_images="Nur Bilder und Infos", zip_images_desc="Logos, Key Art, Screenshots und Faktenblatt ({langs})",
        zip_note="Die ZIP-Dateien werden in deinem Browser aus den Dateien dieser Website erstellt. Große Pakete können einige Minuten dauern.",
        nojs="Für ZIP-Downloads wird JavaScript benötigt. Alle Dateien können unten auch einzeln heruntergeladen werden.",
        cancel="Abbrechen", preparing="{name} wird vorbereitet…", progress="{name} wird heruntergeladen: {loaded} / {total} ({percent} %)",
        done="Fertig: {name} ({total})", failed="Der Download ist fehlgeschlagen. Bitte versuche es erneut oder lade die Dateien unten einzeln herunter.",
        cancelled="Download abgebrochen.", files="Einzelne Dateien",
        cat_info="Faktenblätter", cat_logos="Logos", cat_keyart="Key Art und Figuren", cat_screens="Screenshots", cat_clips="Videos und GIFs",
        download="Herunterladen", about="Über das Spiel", releases="Pressemitteilungen",
        update_note="Update: Die Vollversion erscheint am {date}.", video="Video", video_yt="Auf YouTube ansehen",
        contact="Kontakt", languages="Sprachen", links="Links", privacy="Datenschutzerklärung", back_top="Nach oben",
        new_tab="(öffnet in neuem Tab)",
    ),
}

MONTHS = {
    "en": "January February March April May June July August September October November December".split(),
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split(),
    "pt-BR": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro".split(),
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря".split(),
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split(),
    "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember".split(),
}


def format_date(code: str, d: dt.date) -> str:
    if code in ("ja", "zh-Hans", "zh-Hant"):
        return f"{d.year}年{d.month}月{d.day}日"
    if code == "ko":
        return f"{d.year}년 {d.month}월 {d.day}일"
    m = MONTHS[code][d.month - 1]
    return {
        "en": f"{m} {d.day}, {d.year}",
        "es": f"{d.day} de {m} de {d.year}",
        "pt-BR": f"{d.day} de {m} de {d.year}",
        "ru": f"{d.day} {m} {d.year} г.",
        "fr": f"{d.day} {m} {d.year}",
        "de": f"{d.day}. {m} {d.year}",
    }[code]


# --------------------------------------------------------------------------------------
def esc(text: str) -> str:
    return html.escape(text, quote=True)


def url(path: str) -> str:
    return quote(path, safe="/")


def mb(size: int) -> str:
    return f"{size / 1e6:.0f} MB" if size >= 1e8 else f"{size / 1e6:.1f} MB"


def parse_info(path: Path) -> dict:
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    heads = re.findall(r"^##\s*(.+?)\s*$", text, flags=re.M)
    bodies = [b.strip() for b in re.split(r"^##\s*.+$", text, flags=re.M)[1:]]
    if len(heads) != 5:
        raise SystemExit(f"{path.name}: expected 5 sections, found {len(heads)}")
    blocks = []
    for chunk in re.split(r"\n\s*\n", bodies[0]):
        lines = [line.strip() for line in chunk.split("\n") if line.strip()]
        if lines:
            blocks.append((lines[0], lines[1:]))
    return {
        "heads": heads,
        "facts": blocks,
        "tagline": " ".join(bodies[1].split("\n")).strip(),
        "short": " ".join(bodies[2].split("\n")).strip(),
        "long": [p.strip() for p in bodies[3].split("\n") if p.strip()],
        "features": [l.strip()[1:].strip() for l in bodies[4].split("\n") if l.strip().startswith("-")],
    }


def image_size(path: Path):
    try:
        from PIL import Image  # type: ignore
        with Image.open(path) as im:
            return im.size
    except Exception:
        return None


def video_info(path: Path):
    if not shutil.which("ffprobe"):
        return None
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:format=duration",
         "-of", "json", str(path)], capture_output=True, text=True, check=False)
    try:
        data = json.loads(out.stdout)
        st = data["streams"][0]
        return st["width"], st["height"], float(data["format"]["duration"])
    except Exception:
        return None


def make_thumb(src: Path, dst: Path) -> bool:
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() == ".mp4":
        if not shutil.which("ffmpeg"):
            return dst.exists()
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "4", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=960:-2", "-q:v", "4", str(dst)], check=False)
        return dst.exists()
    try:
        from PIL import Image  # type: ignore
    except ImportError:
        return dst.exists()
    with Image.open(src) as im:
        im.seek(0)
        frame = im.convert("RGBA")
        frame.thumbnail((960, 720))
        bg = Image.new("RGB", frame.size, (16, 18, 20))
        bg.paste(frame, mask=frame.split()[3])
        bg.save(dst, "JPEG", quality=80, optimize=True, progressive=True)
    return True


def inventory() -> dict:
    cats = {}
    for key, folder in CATEGORIES:
        items = []
        for f in sorted((KIT / folder).iterdir()):
            if not f.is_file():
                continue
            rel = f"{folder}/{f.name}"
            item = {"name": f.name, "rel": rel, "size": f.stat().st_size, "ext": f.suffix.lower().lstrip(".")}
            if item["ext"] in ("png", "jpg", "jpeg", "gif"):
                item["dims"] = image_size(f)
            if item["ext"] == "mp4":
                item["video"] = video_info(f)
            if key != "info":
                thumb = THUMBS / folder / (f.stem + ".jpg")
                if make_thumb(f, thumb):
                    item["thumb"] = f"{folder}/{f.stem}.jpg"
            items.append(item)
        cats[key] = items
    return cats


# --------------------------------------------------------------------------------------
def info_item(cats, suffix):
    for item in cats["info"]:
        if item["name"] == f"FFFF_Press_Info_{suffix}.txt":
            return item
    raise SystemExit(f"missing info file for {suffix}")


def zip_sets(code, lang_tag, cats, prefix):
    lang = next(l for l in LANGS if l[0] == code)
    infos = [info_item(cats, lang[4])]
    if code != "en":
        infos.append(info_item(cats, "English"))
    images = cats["logos"] + cats["keyart"] + cats["screens"]

    def files(items):
        return [{"url": prefix + "kit/" + url(i["rel"]), "path": "FFFF_PressKit/" + i["rel"]} for i in items]

    def total(items):
        return sum(i["size"] for i in items)

    sets = {
        "all": infos + images + cats["clips"],
        "clips": cats["clips"],
        "images": infos + images,
    }
    names = {
        "all": f"FFFF_PressKit_{lang_tag}_All.zip",
        "clips": "FFFF_PressKit_Videos_GIFs.zip",
        "images": f"FFFF_PressKit_{lang_tag}_Images_Info.zip",
    }
    langs_label = ", ".join([lang[3]] + (["English"] if code != "en" else []))
    return {k: {"name": names[k], "size": total(v), "files": files(v)} for k, v in sets.items()}, langs_label


def render_facts(code, info, ui):
    facts = info["facts"]
    out = []
    links = []
    for i, (label, values) in enumerate(facts):
        value_text = " ".join(values)
        if all(v.startswith("http") for v in values) and values:
            links.append((label, values[0]))
            continue
        if len(values) == 1 and re.fullmatch(r"[^@\s]+@[^@\s]+", values[0]):
            body = f'<a href="mailto:{esc(values[0])}">{esc(values[0])}</a>'
            out.append(f'<div><dt>{esc(label)}</dt><dd>{body}</dd></div>')
            continue
        if i == 7:  # input: one paragraph
            out.append(f'<div class="is-wide"><dt>{esc(label)}</dt><dd>{esc(value_text)}</dd></div>')
            continue
        if len(values) > 1:  # first line is the value, the rest are notes
            body = esc(values[0]) + "".join(f"<small>{esc(v)}</small>" for v in values[1:])
        else:
            body = esc(value_text)
        wide = ' class="is-wide"' if len(value_text) > 80 else ""
        out.append(f'<div{wide}><dt>{esc(label)}</dt><dd>{body}</dd></div>')
    endonyms = ", ".join(l[3] for l in LANGS)
    out.append(f'<div class="is-wide"><dt>{esc(ui["languages"])}</dt><dd>{esc(endonyms)}</dd></div>')
    if links:
        anchors = " · ".join(
            f'<a href="{esc(href)}" target="_blank" rel="noopener noreferrer">{esc(label)}</a>' for label, href in links)
        out.append(f'<div class="is-wide"><dt>{esc(ui["links"])}</dt><dd>{anchors}'
                   f'<span class="sr-only"> {esc(ui["new_tab"])}</span></dd></div>')
    return "\n            ".join(out)


def release_value(info):
    return info["facts"][4][1][0] if len(info["facts"]) > 4 and info["facts"][4][1] else ""


def render_releases(code, info, ui, prefix):
    rows = []
    for rel in RELEASES:
        title_lang = code if code in rel["titles"] else "en"
        d = dt.date.fromisoformat(rel["date"])
        base = f"{prefix}releases/{rel['slug']}/"
        langs = []
        for lc, fname in rel["files"].items():
            endonym = next(l[3] for l in LANGS if l[0] == lc)
            hl = next(l[2] for l in LANGS if l[0] == lc)
            langs.append(f'<li><a href="{base}{fname}" hreflang="{hl}" lang="{hl}">{esc(endonym)}</a></li>')
        main_file = rel["files"].get(code, rel["files"]["en"])
        title_attr = "" if title_lang == code else ' lang="en"'
        note = ""
        if rel.get("release_date_changed"):
            note = f'<p class="release-list__note">{esc(ui["update_note"].format(date=release_value(info)))}</p>'
        rows.append(f"""
          <li>
            <time datetime="{rel['date']}">{esc(format_date(code, d))}</time>
            <div>
              <a class="release-list__title" href="{base}{main_file}"{title_attr}>{esc(rel['titles'][title_lang])}</a>
              {note}
              <ul class="release-list__langs">{''.join(langs)}</ul>
            </div>
          </li>""")
    return "".join(rows)


def file_card(item, ui, prefix, label=None):
    href = prefix + "kit/" + url(item["rel"])
    meta = [item["ext"].upper()]
    if item.get("dims"):
        meta.append(f"{item['dims'][0]}×{item['dims'][1]}")
    if item.get("video"):
        w, h, dur = item["video"]
        meta.append(f"{w}×{h}")
        meta.append(f"{int(dur // 60)}:{int(dur % 60):02d}")
    meta.append(mb(item["size"]))
    thumb = ""
    if item.get("thumb"):
        thumb = (f'<a class="asset-card__thumb" href="{href}" tabindex="-1" aria-hidden="true">'
                 f'<img src="{prefix}kit-thumbs/{url(item["thumb"])}" alt="" loading="lazy" decoding="async"></a>')
    name = label or item["name"]
    return f"""
          <li class="asset-card">
            {thumb}
            <div class="asset-card__body">
              <strong>{esc(name)}</strong>
              <span>{esc(' · '.join(meta))}</span>
              <a href="{href}" download>{esc(ui['download'])} <span aria-hidden="true">↓</span><span class="sr-only"> {esc(item['name'])}</span></a>
            </div>
          </li>"""


def render_page(lang, cats, infos, updated: dt.date) -> str:
    code, directory, hl, endonym, suffix, locale = lang
    ui = UI[code]
    info = infos[code]
    prefix = "" if directory == "" else "../"
    assets = "../" if directory == "" else "../../"
    page_url = f"{SITE}/press/" + (f"{directory}/" if directory else "")
    lang_tag = code.upper()
    sets, langs_label = zip_sets(code, lang_tag, cats, prefix)
    data = {
        "ui": {k: ui[k] for k in ("preparing", "progress", "done", "failed", "cancelled")},
        "sets": sets,
    }
    alternates = "\n  ".join(
        f'<link rel="alternate" hreflang="{l[2]}" href="{SITE}/press/{(l[1] + "/") if l[1] else ""}">' for l in LANGS)
    current_attr = ' aria-current="page"'
    switcher = "".join(
        f'<li><a href="{prefix}{(l[1] + "/") if l[1] else ""}index.html" hreflang="{l[2]}" lang="{l[2]}"'
        f'{current_attr if l[0] == code else ""}>{esc(l[3])}</a></li>' for l in LANGS)
    data_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    heads = info["heads"]
    release_text = release_value(info)
    email = next((v[0] for _, v in info["facts"] if v and re.fullmatch(r"[^@\s]+@[^@\s]+", v[0])), "contact@genman-games.com")

    info_cards = []
    for l in LANGS:
        item = info_item(cats, l[4])
        href = prefix + "kit/" + url(item["rel"])
        current = ' aria-current="true"' if l[0] == code else ""
        info_cards.append(f'<li><a href="{href}" download hreflang="{l[2]}" lang="{l[2]}"{current}>{esc(l[3])}'
                          f' <span class="lang-list__meta">TXT</span></a></li>')

    def zip_card(key, title, desc):
        s = sets[key]
        return f"""
          <li class="zip-card">
            <strong>{esc(title)}</strong>
            <span>{esc(desc)}</span>
            <span class="zip-card__meta">{esc(s['name'])} · {mb(s['size'])} · {len(s['files'])} files</span>
            <button class="button button--primary" type="button" data-zip="{key}" hidden>
              <span>ZIP · {mb(s['size'])}</span><span aria-hidden="true">↓</span>
            </button>
          </li>"""

    zip_cards = (zip_card("all", ui["zip_all"], ui["zip_all_desc"])
                 + zip_card("clips", ui["zip_clips"], ui["zip_clips_desc"])
                 + zip_card("images", ui["zip_images"], ui["zip_images_desc"].format(langs=langs_label)))

    def grid(key, items, labels=None):
        cards = "".join(file_card(i, ui, prefix, (labels or {}).get(i["name"])) for i in items)
        return f'<ul class="asset-grid">{cards}\n        </ul>'

    pv = next((i for i in cats["clips"] if i["name"] == "FFFFLaunchPV.mp4"), None)
    video_html = ""
    if pv:
        poster = f' poster="{prefix}kit-thumbs/{url(pv["thumb"])}"' if pv.get("thumb") else ""
        video_html = f"""
        <div class="press-video">
          <video controls playsinline preload="none"{poster} aria-label="FFFF Launch PV">
            <source src="{prefix}kit/{url(pv['rel'])}" type="video/mp4">
          </video>
        </div>"""

    long_html = "\n        ".join(f"<p>{esc(p)}</p>" for p in info["long"])
    feats = "\n          ".join(f"<li>{esc(f)}</li>" for f in info["features"])
    nav_new_tab = esc(ui["new_tab"])

    return f"""<!doctype html>
<!-- Generated by tools/build_press.py from docs/press/kit/00_Info/FFFF_Press_Info_{suffix}.txt. Do not edit by hand. -->
<html lang="{hl}">

<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{esc(ui['meta'])}">
  <meta name="theme-color" content="#050607">
  <title>{esc(ui['title'])} — FFFF: Fatal Five Finger Fillet</title>
  <link rel="canonical" href="{page_url}">
  {alternates}
  <link rel="alternate" hreflang="x-default" href="{SITE}/press/">
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="FFFF: Fatal Five Finger Fillet">
  <meta property="og:title" content="{esc(ui['title'])} — FFFF: Fatal Five Finger Fillet">
  <meta property="og:description" content="{esc(info['tagline'])}">
  <meta property="og:url" content="{page_url}">
  <meta property="og:locale" content="{locale}">
  <meta property="og:image" content="{SITE}/Assets/02_KeyArt/Main.png">
  <meta name="twitter:card" content="summary_large_image">
  <link rel="icon" type="image/png" href="{assets}Assets/01_Logos/Character_Icon.png">
  <link rel="stylesheet" href="{assets}styles.css">
  <link rel="stylesheet" href="{prefix}press.css">
  <script src="{prefix}presskit.js" defer></script>
</head>

<body class="policy-page press-page">
  <a class="skip-link" href="#press-content">{esc(ui['skip'])}</a>

  <header class="site-header is-scrolled">
    <div class="site-header__inner shell">
      <a class="site-brand" href="{assets}index.html" aria-label="FFFF: Fatal Five Finger Fillet — {esc(ui['nav_site'])}">
        <span class="site-brand__mark" aria-hidden="true">FFFF</span>
        <span class="site-brand__name">{esc(ui['title'])}</span>
      </a>
      <nav class="press-header-nav" aria-label="{esc(ui['title'])}">
        <a class="press-header-nav__optional" href="#facts">{esc(ui['nav_facts'])}</a>
        <a class="press-header-nav__optional" href="#releases">{esc(ui['nav_releases'])}</a>
        <a href="#assets">{esc(ui['nav_downloads'])}</a>
        <a href="{assets}index.html">{esc(ui['nav_site'])} <span aria-hidden="true">↗</span></a>
      </nav>
    </div>
  </header>

  <main class="press-main" id="press-content">
    <div class="shell">
      <nav class="lang-switch" aria-label="{esc(ui['language'])}">
        <span class="lang-switch__label">{esc(ui['language'])}</span>
        <ul>{switcher}</ul>
      </nav>

      <header class="press-intro">
        <div>
          <p class="eyebrow"><span></span>{esc(ui['eyebrow'])}</p>
          <h1>FFFF <em>{esc(ui['h1'])}</em></h1>
          <p class="press-intro__lead">{esc(info['tagline'])}</p>
          <div class="press-actions">
            <a class="button button--primary" href="#assets"><span>{esc(ui['downloads'])}</span><span aria-hidden="true">↓</span></a>
            <a class="button button--outline" href="#facts"><span>{esc(heads[0])}</span></a>
          </div>
        </div>
        <p class="press-intro__meta">
          <strong>{esc(ui['updated'])}</strong>
          <time datetime="{updated.isoformat()}">{esc(format_date(code, updated))}</time><br>
          {esc(info['facts'][4][0])}: {esc(release_text)}<br>
          {esc(ui['contact_label'])}: <a href="mailto:{esc(email)}">{esc(email)}</a>
        </p>
      </header>

      <section class="press-section" id="facts" aria-labelledby="facts-title">
        <h2 id="facts-title">{esc(heads[0])} <span>01</span></h2>
        <dl class="press-facts">
            {render_facts(code, info, ui)}
        </dl>
      </section>

      <section class="press-section" id="about" aria-labelledby="about-title">
        <h2 id="about-title">{esc(ui['about'])} <span>02</span></h2>
        <h3>{esc(heads[1])}</h3>
        <p>{esc(info['tagline'])}</p>
        <h3>{esc(heads[2])}</h3>
        <p>{esc(info['short'])}</p>
        <h3>{esc(heads[3])}</h3>
        {long_html}
        <h3>{esc(heads[4])}</h3>
        <ul>
          {feats}
        </ul>
      </section>

      <section class="press-section" id="releases" aria-labelledby="releases-title">
        <h2 id="releases-title">{esc(ui['releases'])} <span>03</span></h2>
        <ol class="release-list" reversed>{render_releases(code, info, ui, prefix)}
        </ol>
      </section>

      <section class="press-section" id="assets" aria-labelledby="assets-title">
        <h2 id="assets-title">{esc(ui['downloads'])} <span>04</span></h2>
        <ul class="zip-grid">{zip_cards}
        </ul>
        <div class="zip-status" data-zip-status hidden>
          <progress data-zip-progress value="0" max="1"></progress>
          <p data-zip-text role="status" aria-live="polite"></p>
          <button class="button button--outline" type="button" data-zip-cancel hidden>{esc(ui['cancel'])}</button>
        </div>
        <p class="press-note">{esc(ui['zip_note'])}</p>
        <noscript><p class="press-note">{esc(ui['nojs'])}</p></noscript>

        <h3 id="files">{esc(ui['files'])} — {esc(ui['cat_info'])}</h3>
        <ul class="lang-list">{''.join(info_cards)}</ul>

        <h3>{esc(ui['cat_logos'])}</h3>
        {grid('logos', cats['logos'])}

        <h3>{esc(ui['cat_keyart'])}</h3>
        {grid('keyart', cats['keyart'])}

        <h3>{esc(ui['cat_screens'])}</h3>
        {grid('screens', cats['screens'])}

        <h3>{esc(ui['cat_clips'])}</h3>
        {grid('clips', cats['clips'], {**CLIP_LABELS, 'FFFFLaunchPVGreen.mp4': ui['pv_green']})}
      </section>

      <section class="press-section" id="video" aria-labelledby="video-title">
        <h2 id="video-title">{esc(ui['video'])} <span>05</span></h2>{video_html}
        <p><a href="https://youtu.be/7QykU931Qwk" target="_blank" rel="noopener noreferrer">{esc(ui['video_yt'])}<span class="sr-only"> {nav_new_tab}</span></a></p>
      </section>

      <section class="press-section" id="contact" aria-labelledby="contact-title">
        <h2 id="contact-title">{esc(ui['contact'])} <span>06</span></h2>
        <address class="press-contact">
          <strong>Genman Games</strong>
          <span><a href="mailto:{esc(email)}">{esc(email)}</a></span>
          <span>X: <a href="https://x.com/GENMAN0731700" target="_blank" rel="noopener noreferrer">@GENMAN0731700</a>
            · Discord: <a href="https://discord.gg/FNDWWy5d8W" target="_blank" rel="noopener noreferrer">discord.gg/FNDWWy5d8W</a></span>
        </address>
      </section>
    </div>
  </main>

  <footer class="site-footer">
    <div class="shell site-footer__bottom">
      <p>FFFF: Fatal Five Finger Fillet · Genman Games</p>
      <nav class="site-footer__legal" aria-label="{esc(ui['nav_site'])}">
        <a href="{assets}index.html">{esc(ui['nav_site'])}</a>
        <a href="{assets}privacy-policy.html">{esc(ui['privacy'])}</a>
        <a href="#press-content">{esc(ui['back_top'])} <span aria-hidden="true">↑</span></a>
      </nav>
    </div>
  </footer>

  <script type="application/json" id="presskit-data">{data_json}</script>
</body>

</html>
"""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--updated", help="Last-updated date (YYYY-MM-DD). Default: today.")
    args = parser.parse_args()
    updated = dt.date.fromisoformat(args.updated) if args.updated else dt.date.today()

    cats = inventory()
    infos = {l[0]: parse_info(KIT / "00_Info" / f"FFFF_Press_Info_{l[4]}.txt") for l in LANGS}
    for lang in LANGS:
        out_dir = PRESS / lang[1] if lang[1] else PRESS
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(render_page(lang, cats, infos, updated), encoding="utf-8", newline="\n")
        print("wrote", (out_dir / "index.html").relative_to(ROOT))
    total = sum(i["size"] for items in cats.values() for i in items)
    print(f"kit: {sum(len(v) for v in cats.values())} files, {mb(total)}")
    check_hosting_limits()


def check_hosting_limits():
    """GitHub rejects files over 100 MiB and warns over 50 MiB; a Pages site may be at most 1 GB."""
    files = [p for p in (ROOT / "docs").rglob("*") if p.is_file()]
    for p in files:
        size = p.stat().st_size
        if size >= 100 * 1024 * 1024:
            raise SystemExit(f"ERROR {p.relative_to(ROOT)} is {mb(size)}: GitHub refuses files of 100 MiB or more. "
                             "Re-encode or split it before committing.")
        if size >= 50 * 1024 * 1024:
            print(f"note: {p.relative_to(ROOT)} is {mb(size)} (GitHub warns above 50 MiB; the limit is 100 MiB)")
    site = sum(p.stat().st_size for p in files)
    print(f"docs/ total: {mb(site)} of the 1 GB GitHub Pages limit")
    if site >= 900 * 1000 * 1000:
        print("WARNING: docs/ is close to the 1 GB GitHub Pages limit.")


if __name__ == "__main__":
    main()
