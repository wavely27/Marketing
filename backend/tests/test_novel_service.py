import pytest
import asyncio
from app.services.novel_service import NovelService


@pytest.fixture
def novel_service():
    """创建 NovelService 实例"""
    service = NovelService()
    yield service
    # 清理
    asyncio.run(service.close())


class TestNovelService:
    """NovelService 测试类"""
    
    def test_initialization(self, novel_service):
        """测试服务初始化"""
        assert novel_service is not None
        assert novel_service.BASE_URL == 'https://www.fanqienovel.com'
        assert novel_service.min_delay == 0.5
        assert novel_service.max_delay == 1.5
    
    def test_get_headers(self, novel_service):
        """测试获取请求头"""
        headers = novel_service._get_headers()
        assert 'User-Agent' in headers
        assert 'Referer' in headers
        assert headers['Referer'] == novel_service.BASE_URL
        assert 'Accept' in headers
    
    def test_similarity_ratio(self, novel_service):
        """测试相似度计算"""
        # 完全相同
        ratio1 = novel_service._similarity_ratio('斗破苍穹', '斗破苍穹')
        assert ratio1 == 1.0
        
        # 部分相同
        ratio2 = novel_service._similarity_ratio('斗破苍穹', '斗破')
        assert 0 < ratio2 < 1
        
        # 完全不同
        ratio3 = novel_service._similarity_ratio('斗破苍穹', '完全不同的标题')
        assert ratio3 < 0.5
    
    @pytest.mark.asyncio
    async def test_search_novel_error_handling(self, novel_service):
        """测试搜索错误处理"""
        # 测试空关键词
        result = await novel_service.search_novel('')
        assert isinstance(result, list)
    
    @pytest.mark.asyncio
    async def test_crawl_chapters_validation(self, novel_service):
        """测试章节爬取参数验证"""
        # 测试无效的章节范围
        with pytest.raises(ValueError):
            await novel_service.crawl_chapters('test_id', start=0, end=10)
        
        with pytest.raises(ValueError):
            await novel_service.crawl_chapters('test_id', start=10, end=5)
        
        with pytest.raises(ValueError):
            await novel_service.crawl_chapters('test_id', start=1, end=150)
    
    @pytest.mark.asyncio
    async def test_session_management(self, novel_service):
        """测试会话管理"""
        # 获取会话
        session1 = await novel_service._get_session()
        assert session1 is not None
        
        # 再次获取应该返回同一个会话
        session2 = await novel_service._get_session()
        assert session1 is session2
        
        # 关闭会话
        await novel_service.close()
        assert novel_service.session is None


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
