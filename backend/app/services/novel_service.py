import asyncio
import json
import random
import re
from typing import List, Dict, Optional
from difflib import SequenceMatcher
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Playwright, TimeoutError as PlaywrightTimeoutError
import logging

logger = logging.getLogger(__name__)


class FanqieDecoder:
    """番茄小说字体反爬解码器
    
    番茄小说使用 Unicode 私有使用区 (PUA) 进行字体反爬：
    - 加密字符范围: 0xE3E8 (58344) 到 0xE55B (58715)
    - 每个加密字符对应 CHARSET 表中的一个真实字符
    - 解码公式: real_char = CHARSET[encrypted_code - 0xE3E8]
    """
    
    CODE_ST = 0xE3E8  # 58344
    CODE_ED = 0xE55B  # 58715
    
    # 字符映射表（从开源项目 ying-ck/fanqienovel-downloader 提取）
    CHARSET = [
        "D", "在", "主", "特", "家", "军", "然", "表", "场", "4", "要", "只", "v", "和", "?", "6",
        "别", "还", "g", "现", "儿", "岁", "?", "?", "此", "象", "月", "3", "出", "战", "工", "相",
        "o", "男", "首", "失", "世", "F", "都", "平", "文", "什", "V", "O", "将", "真", "T", "那",
        "当", "?", "会", "立", "些", "u", "是", "十", "张", "学", "气", "大", "爱", "两", "命", "全",
        "后", "东", "性", "通", "被", "1", "它", "乐", "接", "而", "感", "车", "山", "公", "了", "常",
        "以", "何", "可", "话", "先", "p", "i", "叫", "轻", "M", "士", "w", "着", "变", "尔", "快",
        "l", "个", "说", "少", "色", "里", "安", "花", "远", "7", "难", "师", "放", "t", "报", "认",
        "面", "道", "S", "?", "克", "地", "度", "I", "好", "机", "U", "民", "写", "把", "万", "同",
        "水", "新", "没", "书", "电", "吃", "像", "斯", "5", "为", "y", "白", "几", "日", "教", "看",
        "但", "第", "加", "候", "作", "上", "拉", "住", "有", "法", "r", "事", "应", "位", "利", "你",
        "声", "身", "国", "问", "马", "女", "他", "Y", "比", "父", "x", "A", "H", "N", "s", "X",
        "边", "美", "对", "所", "金", "活", "回", "意", "到", "z", "从", "j", "知", "又", "内", "因",
        "点", "Q", "三", "定", "8", "R", "b", "正", "或", "夫", "向", "德", "听", "更", "?", "得",
        "告", "并", "本", "q", "过", "记", "L", "让", "打", "f", "人", "就", "者", "去", "原", "满",
        "体", "做", "经", "K", "走", "如", "孩", "c", "G", "给", "使", "物", "?", "最", "笑", "部",
        "?", "员", "等", "受", "k", "行", "一", "条", "果", "动", "光", "门", "头", "见", "往", "自",
        "解", "成", "处", "天", "能", "于", "名", "其", "发", "总", "母", "的", "死", "手", "入", "路",
        "进", "心", "来", "h", "时", "力", "多", "开", "己", "许", "d", "至", "由", "很", "界", "n",
        "小", "与", "Z", "想", "代", "么", "分", "生", "口", "再", "妈", "望", "次", "西", "风", "种",
        "带", "J", "?", "实", "情", "才", "这", "?", "E", "我", "神", "格", "长", "觉", "间", "年",
        "眼", "无", "不", "亲", "关", "结", "0", "友", "信", "下", "却", "重", "己", "老", "2", "音",
        "字", "m", "呢", "明", "之", "前", "高", "P", "B", "目", "太", "e", "9", "起", "稜", "她",
        "也", "W", "用", "方", "子", "英", "每", "理", "便", "西", "数", "期", "中", "C", "外", "样",
        "a", "海", "们", "任"
    ]
    
    def decode(self, content: str) -> str:
        """解码整个字符串
        
        参数:
            content: 包含加密字符的原始字符串
            
        返回:
            解码后的可读字符串
        """
        result = []
        for char in content:
            code = ord(char)
            if self.CODE_ST <= code <= self.CODE_ED:
                index = code - self.CODE_ST
                if index < len(self.CHARSET):
                    decoded = self.CHARSET[index]
                    if decoded != "?":
                        result.append(decoded)
                        continue
            result.append(char)
        return ''.join(result)


class NovelService:
    """番茄小说网爬虫服务（使用 Playwright）"""
    
    BASE_URL = 'https://fanqienovel.com'
    
    # 随机 User-Agent 列表
    USER_AGENTS = [
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
    ]
    
    def __init__(self):
        """初始化爬虫服务"""
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.min_delay = 0.5
        self.max_delay = 1.5
        self._lock = asyncio.Lock()
        self.decoder = FanqieDecoder()
    
    async def _get_browser(self) -> BrowserContext:
        async with self._lock:
            if self.browser is None or not self.browser.is_connected():
                logger.info('启动 Playwright 浏览器...')
                self.playwright = await async_playwright().start()
                self.browser = await self.playwright.chromium.launch(
                    headless=True,
                    channel='chromium',
                    args=[
                        '--disable-blink-features=AutomationControlled',
                        '--no-sandbox',
                        '--disable-dev-shm-usage',
                    ]
                )
                self.context = await self.browser.new_context(
                    user_agent=random.choice(self.USER_AGENTS),
                    viewport={'width': 1920, 'height': 1080},
                    locale='zh-CN',
                )
                logger.info('浏览器启动成功')
            if self.context is None:
                raise RuntimeError('浏览器上下文初始化失败')
            return self.context
    
    async def _delay(self):
        """实现请求延迟，避免被反爬"""
        delay = random.uniform(self.min_delay, self.max_delay)
        await asyncio.sleep(delay)
    
    def _similarity_ratio(self, a: str, b: str) -> float:
        """计算两个字符串的相似度"""
        return SequenceMatcher(None, a.lower(), b.lower()).ratio()
    
    async def close(self):
        """关闭浏览器"""
        async with self._lock:
            if self.context:
                await self.context.close()
                self.context = None
            if self.browser:
                await self.browser.close()
                self.browser = None
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
            logger.info('浏览器已关闭')
    
    async def search_novel(self, keyword: str) -> List[Dict]:
        """
        搜索小说
        
        参数:
            keyword: 搜索关键词
        
        返回:
            [{"novel_id": "xxx", "title": "xxx", "author": "xxx", "chapters": 0}, ...]
        """
        page: Optional[Page] = None
        try:
            context = await self._get_browser()
            page = await context.new_page()
            
            search_url = f'{self.BASE_URL}/search/{keyword}'
            logger.info(f'搜索小说: {search_url}')
            
            # 添加反爬规避措施
            await page.add_init_script('''
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => false,
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5],
                });
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['zh-CN', 'zh', 'en-US', 'en'],
                });
                window.chrome = {
                    runtime: {}
                };
            ''')
            
            # 添加额外的请求头
            await page.set_extra_http_headers({
                'Accept-Language': 'zh-CN,zh;q=0.9,en-US;q=0.8,en;q=0.7',
                'Accept-Encoding': 'gzip, deflate, br',
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
                'Referer': 'https://fanqienovel.com/',
            })
            
            await page.goto(search_url, wait_until='domcontentloaded', timeout=30000)
            # 增加延迟以避免被检测为机器人
            await asyncio.sleep(random.uniform(2, 4))
            
            # 等待搜索结果加载 - 增加超时时间以应对网络延迟
            try:
                await page.wait_for_selector('.search-book-item', timeout=25000)
                logger.debug('搜索结果项已加载')
            except PlaywrightTimeoutError:
                # 如果超时，检查页面状态并保存快照
                page_content = await page.content()
                
                # 检查是否有"未找到"消息
                if '未找到' in page_content or '没有找到' in page_content:
                    logger.warning(f'搜索未找到关键词 "{keyword}" 的结果')
                    return []
                
                # 检查是否还在加载中
                is_loading = '获取搜索结果中' in page_content
                logger.warning(f'搜索结果加载超时 (仍在加载: {is_loading})')
                
                # 保存 HTML 快照用于调试
                import os
                debug_dir = '/tmp/fanqie_debug'
                os.makedirs(debug_dir, exist_ok=True)
                debug_file = os.path.join(debug_dir, f'search_{keyword}_{int(asyncio.get_event_loop().time())}.html')
                with open(debug_file, 'w', encoding='utf-8') as f:
                    f.write(page_content)
                logger.warning(f'已保存 HTML 快照: {debug_file}')
                
                # 尝试继续处理，即使超时
                logger.info('尝试继续处理页面...')
                await asyncio.sleep(2)
                
                # 再次检查是否有结果
                items_count = await page.evaluate('() => document.querySelectorAll(".search-book-item").length')
                logger.info(f'重新检查后找到 {items_count} 个结果项')
                
                if items_count == 0:
                    return []
            
            results = await page.evaluate('''() => {
                const items = Array.from(document.querySelectorAll('.search-book-item'));
                return items.slice(0, 10).map((item, idx) => {
                    // 尝试多种方式提取标题
                    let title = '';
                    const titleElem = item.querySelector('.book-title, [class*="title"], h2, h3');
                    if (titleElem) {
                        title = titleElem.textContent.trim();
                    } else {
                        // 如果没有找到标题元素，尝试从第一个可点击的元素获取
                        const clickable = item.querySelector('[role="button"], a, div[class*="name"]');
                        if (clickable) {
                            title = clickable.textContent.trim();
                        }
                    }
                    
                    const authorText = item.textContent;
                    const authorMatch = authorText.match(/作者[：:]\\s*([^·已连载中完结\\n]+)/);
                    const author = authorMatch ? authorMatch[1].trim() : '未知';
                    
                    return { title, author, index: idx };
                }).filter(item => item.title && item.title.length > 0);
            }''')
            
            if not results:
                logger.warning(f'未找到关键词 "{keyword}" 的搜索结果')
                return []
            
            logger.info(f'搜索到 {len(results)} 个初步结果')
            
            novels = []
            for result in results[:5]:
                try:
                    async with context.expect_page() as new_page_info:
                        cover = page.locator('.search-book-item').nth(result['index']).locator('.book-cover, button, [role="button"]')
                        await cover.click()
                    
                    new_page = await new_page_info.value
                    novel_url = new_page.url
                    await new_page.close()
                    
                    match = re.search(r'/page/(\d+)', novel_url)
                    if match:
                        novel_id = match.group(1)
                        novels.append({
                            'novel_id': novel_id,
                            'title': result['title'],
                            'author': result['author'],
                            'chapters': 0
                        })
                        logger.info(f'找到小说: {result["title"]} (ID: {novel_id})')
                    
                    await asyncio.sleep(0.5)
                except Exception as e:
                    logger.warning(f'处理搜索结果 {result["title"]} 失败: {e}')
                    continue
            
            if not novels:
                logger.warning(f'未能从搜索结果中提取小说 ID')
                return []
            
            novels.sort(key=lambda x: self._similarity_ratio(keyword, x['title']), reverse=True)
            
            logger.info(f'搜索到 {len(novels)} 个结果')
            return novels
        
        except PlaywrightTimeoutError:
            logger.error(f'搜索超时: {keyword}')
            raise Exception(f'搜索超时，请稍后重试')
        except Exception as e:
            logger.error(f'搜索异常: {e}')
            raise Exception(f'搜索失败: {str(e)}')
        finally:
            if page:
                await page.close()
    
    async def crawl_chapters(
        self,
        novel_id: str,
        start: int = 1,
        end: int = 10
    ) -> List[Dict]:
        """
        爬取章节内容
        
        参数:
            novel_id: 小说 ID
            start: 起始章节号（从 1 开始）
            end: 结束章节号（包含）
        
        返回:
            [{"chapter_num": 1, "title": "xxx", "content": "xxx"}, ...]
        """
        page: Optional[Page] = None
        try:
            if start < 1 or end < start:
                raise ValueError('章节范围无效: start 必须 >= 1，end 必须 >= start')
            
            if end - start + 1 > 100:
                raise ValueError('单次最多爬取 100 章')
            
            context = await self._get_browser()
            page = await context.new_page()
            
            # 1. 获取章节列表（通过 API）
            api_url = f'{self.BASE_URL}/api/reader/directory/detail?bookId={novel_id}'
            logger.info(f'获取章节列表: {api_url}')
            
            await page.goto(api_url, wait_until='domcontentloaded', timeout=30000)
            
            # 解析 JSON 响应
            content = await page.evaluate('() => document.body.textContent')
            try:
                data = json.loads(content)
            except json.JSONDecodeError:
                logger.error(f'解析章节列表 JSON 失败')
                raise Exception(f'获取章节列表失败: 无效的响应格式')
            
            # 提取章节 ID 列表
            chapter_ids = data.get('data', {}).get('allItemIds', [])
            if not chapter_ids:
                # 尝试其他可能的字段
                chapter_ids = data.get('data', {}).get('chapterIds', [])
            
            if not chapter_ids:
                logger.warning(f'未找到小说 {novel_id} 的章节列表')
                raise Exception(f'小说不存在或无章节: {novel_id}')
            
            logger.info(f'共 {len(chapter_ids)} 章，准备爬取第 {start} 到 {end} 章')
            
            # 2. 爬取章节内容
            chapters = []
            actual_end = min(end, len(chapter_ids))
            
            for idx in range(start - 1, actual_end):
                chapter_id = chapter_ids[idx]
                chapter_num = idx + 1
                
                try:
                    await self._delay()
                    
                    reader_url = f'{self.BASE_URL}/reader/{chapter_id}'
                    logger.info(f'爬取第 {chapter_num} 章: {reader_url}')
                    
                    await page.goto(reader_url, wait_until='domcontentloaded', timeout=30000)
                    
                    # 等待内容加载
                    try:
                        await page.wait_for_selector('.muye-reader-content, .content, [class*="content"]', timeout=10000)
                    except PlaywrightTimeoutError:
                        logger.warning(f'第 {chapter_num} 章内容加载超时')
                    
                    # 提取章节数据
                    chapter_data = await page.evaluate('''() => {
                        // 提取标题
                        const titleElem = document.querySelector('h1, .title, [class*="title"], [class*="chapter-name"]');
                        const title = titleElem ? titleElem.textContent.trim() : '';
                        
                        // 提取内容
                        const contentSelectors = [
                            '.muye-reader-content',
                            '.content',
                            '[class*="reader-content"]',
                            '[class*="chapter-content"]',
                            'article'
                        ];
                        
                        let content = '';
                        for (const selector of contentSelectors) {
                            const elem = document.querySelector(selector);
                            if (elem) {
                                // 获取所有段落
                                const paragraphs = elem.querySelectorAll('p');
                                if (paragraphs.length > 0) {
                                    content = Array.from(paragraphs)
                                        .map(p => p.textContent.trim())
                                        .filter(t => t)
                                        .join('\\n\\n');
                                } else {
                                    content = elem.textContent.trim();
                                }
                                if (content) break;
                            }
                        }
                        
                        return { title, content };
                    }''')
                    
                    raw_content = chapter_data['content'] or '内容加载失败'
                    decoded_content = self.decoder.decode(raw_content)
                    decoded_title = self.decoder.decode(chapter_data['title']) if chapter_data['title'] else f'第 {chapter_num} 章'
                    
                    chapters.append({
                        'chapter_num': chapter_num,
                        'title': decoded_title,
                        'content': decoded_content,
                        'url': reader_url
                    })
                    
                    logger.info(f'已爬取: 第 {chapter_num} 章 - {decoded_title}')
                
                except Exception as e:
                    logger.error(f'爬取第 {chapter_num} 章失败: {e}')
                    chapters.append({
                        'chapter_num': chapter_num,
                        'title': f'第 {chapter_num} 章',
                        'content': f'章节加载失败: {str(e)}',
                        'url': ''
                    })
            
            if not chapters:
                raise Exception(f'未能成功爬取任何章节')
            
            return chapters
        
        except ValueError as e:
            logger.error(f'参数错误: {e}')
            raise
        except PlaywrightTimeoutError:
            logger.error(f'爬取超时: {novel_id}')
            raise Exception(f'爬取超时，请稍后重试')
        except Exception as e:
            logger.error(f'爬取异常: {e}')
            raise
        finally:
            if page:
                await page.close()
    
    async def get_novel_info(self, novel_id: str) -> Dict:
        """
        获取小说详细信息
        
        参数:
            novel_id: 小说 ID
        
        返回:
            {"novel_id": "xxx", "title": "xxx", "author": "xxx", "description": "xxx", "chapters": 100}
        """
        page: Optional[Page] = None
        try:
            context = await self._get_browser()
            page = await context.new_page()
            
            novel_url = f'{self.BASE_URL}/page/{novel_id}'
            logger.info(f'获取小说信息: {novel_url}')
            
            await page.goto(novel_url, wait_until='domcontentloaded', timeout=30000)
            await self._delay()
            
            # 等待页面加载
            try:
                await page.wait_for_selector('h1, .title, [class*="book-name"]', timeout=10000)
            except PlaywrightTimeoutError:
                logger.warning(f'小说页面加载超时')
            
            # 提取小说信息
            info = await page.evaluate('''() => {
                // 提取标题
                const titleElem = document.querySelector('h1, .title, [class*="book-name"], [class*="novel-title"]');
                const title = titleElem ? titleElem.textContent.trim() : '未知';
                
                // 提取作者
                const authorSelectors = [
                    '.author',
                    '[class*="author"]',
                    '[class*="writer"]',
                    'a[href*="/author/"]'
                ];
                let author = '未知作者';
                for (const selector of authorSelectors) {
                    const elem = document.querySelector(selector);
                    if (elem) {
                        author = elem.textContent.trim().replace(/^作者[：:]/i, '');
                        break;
                    }
                }
                
                // 提取简介
                const descSelectors = [
                    '.description',
                    '[class*="desc"]',
                    '[class*="intro"]',
                    '[class*="summary"]'
                ];
                let description = '';
                for (const selector of descSelectors) {
                    const elem = document.querySelector(selector);
                    if (elem) {
                        description = elem.textContent.trim();
                        break;
                    }
                }
                
                // 提取章节数（从页面文本中查找）
                let chapters = 0;
                const pageText = document.body.textContent;
                const chapterMatch = pageText.match(/(\\d+)\\s*章/);
                if (chapterMatch) {
                    chapters = parseInt(chapterMatch[1], 10);
                }
                
                return { title, author, description, chapters };
            }''')
            
            # 如果页面没有章节数，尝试通过 API 获取
            if info['chapters'] == 0:
                try:
                    api_url = f'{self.BASE_URL}/api/reader/directory/detail?bookId={novel_id}'
                    await page.goto(api_url, wait_until='domcontentloaded', timeout=15000)
                    content = await page.evaluate('() => document.body.textContent')
                    data = json.loads(content)
                    chapter_ids = data.get('data', {}).get('allItemIds', [])
                    info['chapters'] = len(chapter_ids)
                except Exception as e:
                    logger.debug(f'通过 API 获取章节数失败: {e}')
            
            return {
                'novel_id': novel_id,
                'title': info['title'],
                'author': info['author'],
                'description': info['description'],
                'chapters': info['chapters'],
                'url': novel_url
            }
        
        except PlaywrightTimeoutError:
            logger.error(f'获取小说信息超时: {novel_id}')
            raise Exception(f'获取小说信息超时，请稍后重试')
        except Exception as e:
            logger.error(f'获取小说信息失败: {e}')
            raise
        finally:
            if page:
                await page.close()


# 创建全局实例
novel_service = NovelService()
