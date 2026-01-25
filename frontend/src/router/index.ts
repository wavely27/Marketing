import { createRouter, createWebHistory } from 'vue-router'
import HomeView from '../views/HomeView.vue'
import NovelCrawlerView from '../views/NovelCrawlerView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'home',
      component: HomeView
    },
    {
      path: '/novel-crawler',
      name: 'novel-crawler',
      component: NovelCrawlerView
    }
  ]
})

export default router
