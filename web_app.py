import sqlite3
import logging
import traceback
import sys
from flask import Flask, render_template, jsonify, request

# 配置日志记录
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('web_app.log', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

# 全局变量存储数据库管理器
global_db_manager = None
global_drop_rate_db = None

def set_global_db_manager(db_manager):
    """设置全局数据库管理器"""
    global global_db_manager
    global_db_manager = db_manager
    logger.info(f"设置全局数据库管理器: {db_manager}")

def set_global_drop_rate_db(drop_rate_db):
    """设置全局爆率数据库管理器"""
    global global_drop_rate_db
    global_drop_rate_db = drop_rate_db
    logger.info(f"设置全局爆率数据库管理器: {drop_rate_db}")

# 创建Flask应用
app = Flask(__name__)

@app.route('/')
def index():
    """主页面 - 直接返回HTML内容，不依赖模板文件"""
    logger.info("访问主页面")
    html_content = '''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>典狱长数据查询系统</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        body {
            font-family: 'Microsoft YaHei', Arial, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            min-height: 100vh;
            color: #333;
        }
        
        .container {
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
        }
        
        .header {
            text-align: center;
            margin-bottom: 30px;
            color: white;
        }
        
        .header h1 {
            font-size: 2.5em;
            margin-bottom: 10px;
            text-shadow: 2px 2px 4px rgba(0,0,0,0.3);
        }
        
        .header p {
            font-size: 1.2em;
            opacity: 0.9;
            margin-bottom: 10px;
        }
        
        .server-version {
            background: rgba(255, 255, 255, 0.15);
            padding: 8px 16px;
            border-radius: 20px;
            display: inline-block;
            font-size: 1em;
            font-weight: bold;
            backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.2);
        }
        
        .tabs {
            display: flex;
            background: white;
            border-radius: 10px 10px 0 0;
            overflow: hidden;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .tab {
            flex: 1;
            padding: 15px 20px;
            background: #f8f9fa;
            border: none;
            cursor: pointer;
            font-size: 16px;
            font-weight: bold;
            transition: all 0.3s ease;
            color: #666;
        }
        
        .tab:hover {
            background: #e9ecef;
        }
        
        .tab.active {
            background: #007bff;
            color: white;
        }
        
        .tab-content {
            background: white;
            border-radius: 0 0 10px 10px;
            padding: 20px;
            min-height: 600px;
            box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        }
        
        .tab-content:not(.active) {
            display: none;
        }
        
        .search-box {
            margin-bottom: 20px;
        }
        
        .search-box input {
            width: 100%;
            padding: 12px 15px;
            border: 2px solid #e9ecef;
            border-radius: 25px;
            font-size: 16px;
            transition: border-color 0.3s ease;
        }
        
        .search-box input:focus {
            outline: none;
            border-color: #007bff;
        }
        
        .list-container {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
            max-height: 500px;
            overflow-y: auto;
        }
        
        .list-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
            border: 2px solid transparent;
        }
        
        .list-item:hover {
            background: #e9ecef;
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        
        .detail-container {
            display: none;
        }
        
        .back-btn {
            background: #6c757d;
            color: white;
            border: none;
            padding: 10px 20px;
            border-radius: 5px;
            cursor: pointer;
            margin-bottom: 20px;
            font-size: 14px;
            transition: background 0.3s ease;
        }
        
        .back-btn:hover {
            background: #5a6268;
        }
        
        .detail-list-container {
            display: grid;
            grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
            gap: 15px;
            max-height: 500px;
            overflow-y: auto;
        }
        
        .detail-item {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 8px;
            cursor: pointer;
            transition: all 0.3s ease;
            border: 2px solid transparent;
        }
        
        .detail-item:hover {
            background: #e9ecef;
            transform: translateY(-2px);
            box-shadow: 0 4px 8px rgba(0,0,0,0.1);
        }
        
        .detail-item h3 {
            color: #007bff;
            margin-bottom: 8px;
            font-size: 16px;
        }
        
        .detail-item p {
            margin: 3px 0;
            color: #666;
            font-size: 14px;
        }
        
        .probability {
            padding: 2px 8px;
            border-radius: 12px;
            font-size: 12px;
            margin-left: 10px;
            font-weight: bold;
        }
        
        /* 物品颜色分类 */
        .item-white {
            background: rgba(255, 255, 255, 0.9) !important;
            border-left: 4px solid #d1d1d1 !important;
        }
        
        .item-green {
            background: rgba(144, 238, 144, 0.8) !important;
            border-left: 4px solid #90ee90 !important;
        }
        
        .item-blue {
            background: rgba(173, 216, 230, 0.8) !important;
            border-left: 4px solid #add8e6 !important;
        }
        
        .item-purple {
            background: rgba(221, 160, 221, 0.8) !important;
            border-left: 4px solid #dda0dd !important;
        }
        
        .item-orange {
            background: rgba(255, 165, 0, 0.8) !important;
            border-left: 4px solid #ffa500 !important;
        }
        
        .item-red {
            background: rgba(255, 182, 193, 0.8) !important;
            border-left: 4px solid #ffb6c1 !important;
        }
        
        .probability-white {
            background: #d1d1d1;
            color: #333;
        }
        
        .probability-green {
            background: #90ee90;
            color: #333;
        }
        
        .probability-blue {
            background: #add8e6;
            color: #333;
        }
        
        .probability-purple {
            background: #dda0dd;
            color: #333;
        }
        
        .probability-orange {
            background: #ffa500;
            color: #333;
        }
        
        .probability-red {
            background: #ffb6c1;
            color: #333;
        }
        
        .section-divider {
            height: 2px;
            background: linear-gradient(90deg, transparent, #007bff, transparent);
            margin: 30px 0;
            border-radius: 1px;
        }
        
        .section-title {
            font-size: 1.5em;
            color: #007bff;
            margin: 20px 0 15px 0;
            padding-bottom: 10px;
            border-bottom: 2px solid #e9ecef;
        }
        
        .loading {
            text-align: center;
            padding: 40px;
            color: #666;
            font-size: 16px;
        }
        
        .error {
            text-align: center;
            padding: 40px;
            color: #dc3545;
            font-size: 16px;
        }
        
        /* 滚动条样式 */
        ::-webkit-scrollbar {
            width: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background: #f1f1f1;
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb {
            background: #c1c1c1;
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background: #a8a8a8;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>典狱长数据查询系统</h1>
            <p>查询怪物爆率、地图信息、物品掉落</p>
            <div class="server-version" id="serverVersion">服务端版本加载中...</div>
        </div>
        
        <div class="tabs">
            <button class="tab active" onclick="switchTab('maps')">地图查询</button>
            <button class="tab" onclick="switchTab('monsters')">怪物查询</button>
            <button class="tab" onclick="switchTab('items')">物品查询</button>
        </div>
        
        <div class="tab-content active" id="maps">
            <div class="search-box">
                <input type="text" id="mapSearch" placeholder="搜索地图..." oninput="filterMaps()">
            </div>
            <div id="mapList" class="list-container">
                <div class="loading">加载中...</div>
            </div>
            <div id="mapDetail" class="detail-container" style="display: none;">
                <button class="back-btn" onclick="showMapList()">返回地图列表</button>
                <div id="mapDetailContent"></div>
            </div>
        </div>
        
        <div class="tab-content" id="monsters">
            <div class="search-box">
                <input type="text" id="monsterSearch" placeholder="搜索怪物..." oninput="filterMonsters()">
            </div>
            <div id="monsterList" class="list-container">
                <div class="loading">加载中...</div>
            </div>
            <div id="monsterDetail" class="detail-container" style="display: none;">
                <button class="back-btn" onclick="showMonsterList()">返回怪物列表</button>
                <div id="monsterDetailContent"></div>
            </div>
        </div>
        
        <div class="tab-content" id="items">
            <div class="search-box">
                <input type="text" id="itemSearch" placeholder="搜索物品..." oninput="filterItems()">
            </div>
            <div id="itemList" class="list-container">
                <div class="loading">加载中...</div>
            </div>
            <div id="itemDetail" class="detail-container" style="display: none;">
                <button class="back-btn" onclick="showItemList()">返回物品列表</button>
                <div id="itemDetailContent"></div>
            </div>
        </div>
    </div>

    <script>
        let maps = [];
        let monsters = [];
        let items = [];
        
        // 获取服务端版本信息
        async function loadServerVersion() {
            try {
                const response = await fetch('/api/server-version');
                const data = await response.json();
                document.getElementById('serverVersion').textContent = "当前版本: " + data.server_name;
            } catch (error) {
                document.getElementById('serverVersion').textContent = '服务端版本未知';
            }
        }
        
        // 根据爆率判断物品颜色等级
        function getItemColorClass(probability) {
            if (!probability) return 'item-white';
            
            // 解析爆率，提取分母
            const match = probability.match(/\\/(\d+)/);
            if (!match) return 'item-white';
            
            const denominator = parseInt(match[1]);
            
            // 根据分母大小判断颜色等级（修正顺序）
            if (denominator <= 10) return 'item-white';      // 1/10 及以下 - 白色（最常见）
            else if (denominator <= 50) return 'item-green'; // 1/50 及以下 - 绿色
            else if (denominator <= 200) return 'item-blue'; // 1/200 及以下 - 蓝色
            else if (denominator <= 1000) return 'item-purple'; // 1/1000 及以下 - 紫色
            else if (denominator <= 5000) return 'item-orange'; // 1/5000 及以下 - 橙色
            else return 'item-red';                          // 其他 - 红色（最稀有）
        }
        
        // 根据爆率判断概率标签颜色
        function getProbabilityColorClass(probability) {
            if (!probability) return 'probability-white';
            
            const match = probability.match(/\\/(\d+)/);
            if (!match) return 'probability-white';
            
            const denominator = parseInt(match[1]);
            
            if (denominator <= 10) return 'probability-white';
            else if (denominator <= 50) return 'probability-green';
            else if (denominator <= 200) return 'probability-blue';
            else if (denominator <= 1000) return 'probability-purple';
            else if (denominator <= 5000) return 'probability-orange';
            else return 'probability-red';
        }
        
        // 切换标签页
        function switchTab(tabName) {
            // 隐藏所有内容
            document.querySelectorAll('.tab-content').forEach(content => {
                content.classList.remove('active');
            });
            document.querySelectorAll('.tab').forEach(tab => {
                tab.classList.remove('active');
            });
            
            // 显示选中的内容
            document.getElementById(tabName).classList.add('active');
            event.target.classList.add('active');
            
            // 加载数据
            if (tabName === 'maps' && maps.length === 0) {
                loadMaps();
            } else if (tabName === 'monsters' && monsters.length === 0) {
                loadMonsters();
            } else if (tabName === 'items' && items.length === 0) {
                loadItems();
            }
        }
        
        // 加载地图列表
        async function loadMaps() {
            try {
                const response = await fetch('/api/maps');
                maps = await response.json();
                displayMaps(maps);
            } catch (error) {
                document.getElementById('mapList').innerHTML = '<div class="error">加载失败</div>';
            }
        }
        
        // 显示地图列表
        function displayMaps(mapsToShow) {
            const container = document.getElementById('mapList');
            if (mapsToShow.length === 0) {
                container.innerHTML = '<div class="error">没有找到地图</div>';
                return;
            }
            
            container.innerHTML = mapsToShow.map(map => 
                `<div class="list-item" onclick="showMapDetail('${map.name}')">${map.alias}</div>`
            ).join('');
        }
        
        // 过滤地图
        function filterMaps() {
            const searchTerm = document.getElementById('mapSearch').value.toLowerCase();
            const filteredMaps = maps.filter(map => 
                map.alias.toLowerCase().includes(searchTerm) || map.name.toLowerCase().includes(searchTerm)
            );
            displayMaps(filteredMaps);
        }
        
        // 显示地图详情
        async function showMapDetail(mapName) {
            try {
                const response = await fetch(`/api/map/${encodeURIComponent(mapName)}`);
                const data = await response.json();
                const monsters = data.monsters;
                const mapAlias = data.map_alias;
                
                document.getElementById('mapList').style.display = 'none';
                document.getElementById('mapDetail').style.display = 'block';
                
                const content = document.getElementById('mapDetailContent');
                content.innerHTML = `
                    <h2>${mapAlias}</h2>
                    <h3>怪物刷新信息：</h3>
                    <div class="detail-list-container">
                        ${monsters.map(monster => `
                            <div class="detail-item" data-monster="${monster.name}" onclick="jumpToMonsterDetail(this.dataset.monster)">
                                <h3>${monster.name}</h3>
                                <p>坐标: (${monster.x}, ${monster.y})</p>
                                <p>范围: ${monster.range}</p>
                                <p>数量: ${monster.count}</p>
                                <p>刷新时间: ${monster.refresh_time} 分钟</p>
                            </div>
                        `).join('')}
                    </div>
                `;
            } catch (error) {
                document.getElementById('mapDetailContent').innerHTML = '<div class="error">加载失败</div>';
            }
        }
        
        // 显示地图列表
        function showMapList() {
            document.getElementById('mapList').style.display = 'grid';
            document.getElementById('mapDetail').style.display = 'none';
        }
        
        // 加载怪物列表
        async function loadMonsters() {
            try {
                const response = await fetch('/api/monsters');
                monsters = await response.json();
                displayMonsters(monsters);
            } catch (error) {
                document.getElementById('monsterList').innerHTML = '<div class="error">加载失败</div>';
            }
        }
        
        // 显示怪物列表
        function displayMonsters(monstersToShow) {
            const container = document.getElementById('monsterList');
            if (monstersToShow.length === 0) {
                container.innerHTML = '<div class="error">没有找到怪物</div>';
                return;
            }
            
            container.innerHTML = monstersToShow.map(monster => 
                `<div class="list-item" onclick="showMonsterDetail('${monster}')">${monster}</div>`
            ).join('');
        }
        
        // 过滤怪物
        function filterMonsters() {
            const searchTerm = document.getElementById('monsterSearch').value.toLowerCase();
            const filteredMonsters = monsters.filter(monster => monster.toLowerCase().includes(searchTerm));
            displayMonsters(filteredMonsters);
        }
        
        // 显示怪物详情
        async function showMonsterDetail(monsterName) {
            try {
                console.log('显示怪物详情:', monsterName);
                const response = await fetch(`/api/monster/${encodeURIComponent(monsterName)}`);
                const data = await response.json();
                
                document.getElementById('monsterList').style.display = 'none';
                document.getElementById('monsterDetail').style.display = 'block';
                
                const content = document.getElementById('monsterDetailContent');
                content.innerHTML = `
                    <h2>${monsterName}</h2>
                    
                    <div class="section-title">爆出物品：</div>
                    <div class="detail-list-container">
                        ${data.items.map(item => {
                            const itemColorClass = getItemColorClass(item.probability);
                            const probColorClass = getProbabilityColorClass(item.probability);
                            return `
                                <div class="detail-item ${itemColorClass}" data-item="${item.name}" onclick="jumpToItemDetail(this.dataset.item)">
                                    <h3>${item.name} <span class="probability ${probColorClass}">${item.probability}</span></h3>
                                </div>
                            `;
                        }).join('')}
                    </div>
                    
                    <div class="section-divider"></div>
                    
                    <div class="section-title">出现地图：</div>
                    <div class="detail-list-container">
                        ${data.maps.map(map => `
                            <div class="detail-item" data-map="${map.map_name}" onclick="jumpToMapDetail(this.dataset.map)">
                                <h3>${map.map_alias}</h3>
                                <p>坐标: (${map.x}, ${map.y})</p>
                                <p>范围: ${map.range}</p>
                                <p>数量: ${map.count}</p>
                                <p>刷新时间: ${map.refresh_time} 分钟</p>
                            </div>
                        `).join('')}
                    </div>
                `;
            } catch (error) {
                console.error('显示怪物详情失败:', error);
                document.getElementById('monsterDetailContent').innerHTML = '<div class="error">加载失败</div>';
            }
        }
        
        // 显示怪物列表
        function showMonsterList() {
            document.getElementById('monsterList').style.display = 'grid';
            document.getElementById('monsterDetail').style.display = 'none';
        }
        
        // 加载物品列表
        async function loadItems() {
            try {
                const response = await fetch('/api/items');
                items = await response.json();
                displayItems(items);
            } catch (error) {
                document.getElementById('itemList').innerHTML = '<div class="error">加载失败</div>';
            }
        }
        
        // 显示物品列表
        function displayItems(itemsToShow) {
            const container = document.getElementById('itemList');
            if (itemsToShow.length === 0) {
                container.innerHTML = '<div class="error">没有找到物品</div>';
                return;
            }
            
            container.innerHTML = itemsToShow.map(item => 
                `<div class="list-item" onclick="showItemDetail('${item}')">${item}</div>`
            ).join('');
        }
        
        // 过滤物品
        function filterItems() {
            const searchTerm = document.getElementById('itemSearch').value.toLowerCase();
            const filteredItems = items.filter(item => item.toLowerCase().includes(searchTerm));
            displayItems(filteredItems);
        }
        
        // 显示物品详情
        async function showItemDetail(itemName) {
            try {
                console.log('显示物品详情:', itemName);
                const response = await fetch(`/api/item/${encodeURIComponent(itemName)}`);
                const data = await response.json();
                
                document.getElementById('itemList').style.display = 'none';
                document.getElementById('itemDetail').style.display = 'block';
                
                const content = document.getElementById('itemDetailContent');
                content.innerHTML = `
                    <h2>${itemName}</h2>
                    
                    <div class="section-title">爆出怪物：</div>
                    <div class="detail-list-container">
                        ${data.monsters.map(monster => {
                            const itemColorClass = getItemColorClass(monster.probability);
                            const probColorClass = getProbabilityColorClass(monster.probability);
                            return `
                                <div class="detail-item ${itemColorClass}" data-monster="${monster.name}" onclick="jumpToMonsterDetail(this.dataset.monster)">
                                    <h3>${monster.name} <span class="probability ${probColorClass}">${monster.probability}</span></h3>
                                </div>
                            `;
                        }).join('')}
                    </div>
                `;
            } catch (error) {
                console.error('显示物品详情失败:', error);
                document.getElementById('itemDetailContent').innerHTML = '<div class="error">加载失败</div>';
            }
        }
        
        // 显示物品列表
        function showItemList() {
            document.getElementById('itemList').style.display = 'grid';
            document.getElementById('itemDetail').style.display = 'none';
        }
        
        // 跳转到怪物详情（跨标签页）
        async function jumpToMonsterDetail(monsterName) {
            // 切换到怪物查询标签页
            switchTab('monsters');
            
            // 等待标签页切换完成后再显示详情
            setTimeout(async () => {
                try {
                    const response = await fetch(`/api/monster/${encodeURIComponent(monsterName)}`);
                    const data = await response.json();
                    
                    document.getElementById('monsterList').style.display = 'none';
                    document.getElementById('monsterDetail').style.display = 'block';
                    
                    const content = document.getElementById('monsterDetailContent');
                    content.innerHTML = `
                        <h2>${monsterName}</h2>
                        
                        <div class="section-title">爆出物品：</div>
                        <div class="detail-list-container">
                            ${data.items.map(item => {
                                const itemColorClass = getItemColorClass(item.probability);
                                const probColorClass = getProbabilityColorClass(item.probability);
                                return `
                                    <div class="detail-item ${itemColorClass}" data-item="${item.name}" onclick="jumpToItemDetail(this.dataset.item)">
                                        <h3>${item.name} <span class="probability ${probColorClass}">${item.probability}</span></h3>
                                    </div>
                                `;
                            }).join('')}
                        </div>
                        
                        <div class="section-divider"></div>
                        
                        <div class="section-title">出现地图：</div>
                        <div class="detail-list-container">
                            ${data.maps.map(map => `
                                <div class="detail-item" data-map="${map.map_name}" onclick="jumpToMapDetail(this.dataset.map)">
                                    <h3>${map.map_alias}</h3>
                                    <p>坐标: (${map.x}, ${map.y})</p>
                                    <p>范围: ${map.range}</p>
                                    <p>数量: ${map.count}</p>
                                    <p>刷新时间: ${map.refresh_time} 分钟</p>
                                </div>
                            `).join('')}
                        </div>
                    `;
                } catch (error) {
                    console.error('跳转到怪物详情失败:', error);
                    document.getElementById('monsterDetailContent').innerHTML = '<div class="error">加载失败</div>';
                }
            }, 100);
        }
        
        // 跳转到物品详情（跨标签页）
        async function jumpToItemDetail(itemName) {
            // 切换到物品查询标签页
            switchTab('items');
            
            // 等待标签页切换完成后再显示详情
            setTimeout(async () => {
                try {
                    const response = await fetch(`/api/item/${encodeURIComponent(itemName)}`);
                    const data = await response.json();
                    
                    document.getElementById('itemList').style.display = 'none';
                    document.getElementById('itemDetail').style.display = 'block';
                    
                    const content = document.getElementById('itemDetailContent');
                    content.innerHTML = `
                        <h2>${itemName}</h2>
                        
                        <div class="section-title">爆出怪物：</div>
                        <div class="detail-list-container">
                            ${data.monsters.map(monster => {
                                const itemColorClass = getItemColorClass(monster.probability);
                                const probColorClass = getProbabilityColorClass(monster.probability);
                                return `
                                    <div class="detail-item ${itemColorClass}" data-monster="${monster.name}" onclick="jumpToMonsterDetail(this.dataset.monster)">
                                        <h3>${monster.name} <span class="probability ${probColorClass}">${monster.probability}</span></h3>
                                    </div>
                                `;
                            }).join('')}
                        </div>
                    `;
                } catch (error) {
                    console.error('跳转到物品详情失败:', error);
                    document.getElementById('itemDetailContent').innerHTML = '<div class="error">加载失败</div>';
                }
            }, 100);
        }
        
        // 跳转到地图详情（跨标签页）
        async function jumpToMapDetail(mapName) {
            // 切换到地图查询标签页
            switchTab('maps');
            
            // 等待标签页切换完成后再显示详情
            setTimeout(async () => {
                try {
                    const response = await fetch(`/api/map/${encodeURIComponent(mapName)}`);
                    const data = await response.json();
                    const monsters = data.monsters;
                    const mapAlias = data.map_alias;
                    
                    document.getElementById('mapList').style.display = 'none';
                    document.getElementById('mapDetail').style.display = 'block';
                    
                    const content = document.getElementById('mapDetailContent');
                    content.innerHTML = `
                        <h2>${mapAlias}</h2>
                        <h3>怪物刷新信息：</h3>
                        <div class="detail-list-container">
                            ${monsters.map(monster => `
                                <div class="detail-item" data-monster="${monster.name}" onclick="jumpToMonsterDetail(this.dataset.monster)">
                                    <h3>${monster.name}</h3>
                                    <p>坐标: (${monster.x}, ${monster.y})</p>
                                    <p>范围: ${monster.range}</p>
                                    <p>数量: ${monster.count}</p>
                                    <p>刷新时间: ${monster.refresh_time} 分钟</p>
                                </div>
                            `).join('')}
                        </div>
                    `;
                } catch (error) {
                    console.error('跳转到地图详情失败:', error);
                    document.getElementById('mapDetailContent').innerHTML = '<div class="error">加载失败</div>';
                }
            }, 100);
        }
        
        // 页面加载时加载地图数据和服务端版本
        window.onload = function() {
            loadMaps();
            loadServerVersion();
        };
    </script>
</body>
</html>'''
    
    return html_content

@app.route('/test')
def test():
    logger.info("访问测试页面")
    return jsonify({
        "status": "ok", 
        "message": "Flask服务器正常运行",
        "db_manager": "已设置" if global_db_manager else "未设置",
        "port": "正常"
    })

@app.route('/api/maps')
def get_maps():
    """获取所有地图列表"""
    logger.info("获取地图列表")
    try:
        if not global_db_manager:
            logger.error("数据库未初始化，无法获取地图列表")
            return jsonify({"error": "数据库未初始化"}), 500
        
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        logger.info(f"地图表名: {global_db_manager.map_table}")
        
        conn = sqlite3.connect(global_db_manager.db_path)
        cursor = conn.cursor()
        
        query = "SELECT DISTINCT map_name, map_alias FROM {} ORDER BY map_alias".format(global_db_manager.map_table)
        logger.info(f"执行SQL查询: {query}")
        
        cursor.execute(query)
        maps = []
        for row in cursor.fetchall():
            map_name, map_alias = row
            maps.append({
                'name': map_name,
                'alias': map_alias or map_name
            })
        conn.close()
        logger.info(f"成功获取地图列表，共 {len(maps)} 条")
        return jsonify(maps)
    except Exception as e:
        logger.error(f"获取地图列表时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取地图列表失败: {str(e)}"}), 500

@app.route('/api/map/<map_name>')
def get_map_monsters(map_name):
    """获取指定地图的怪物信息"""
    logger.info(f"获取地图 '{map_name}' 的怪物信息")
    try:
        if not global_db_manager:
            logger.error("数据库未初始化，无法获取地图怪物信息")
            return jsonify({"error": "数据库未初始化"}), 500
        
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        logger.info(f"地图表名: {global_db_manager.map_table}")
        
        conn = sqlite3.connect(global_db_manager.db_path)
        cursor = conn.cursor()
        
        query = '''
            SELECT monster_name, x, y, range_val, count, refresh_time, map_alias
            FROM {} WHERE map_name = ?
            ORDER BY monster_name
        '''.format(global_db_manager.map_table)
        logger.info(f"执行SQL查询: {query}")
        logger.info(f"查询参数: map_name = {map_name}")
        
        cursor.execute(query, (map_name,))
        monsters = []
        map_alias = map_name
        for row in cursor.fetchall():
            monsters.append({
                'name': row[0],
                'x': row[1],
                'y': row[2],
                'range': row[3],
                'count': row[4],
                'refresh_time': row[5]
            })
            map_alias = row[6] if row[6] else map_name
        conn.close()
        logger.info(f"成功获取地图 '{map_name}' 的怪物信息，共 {len(monsters)} 个怪物")
        return jsonify({
            'monsters': monsters,
            'map_alias': map_alias
        })
    except Exception as e:
        logger.error(f"获取地图 '{map_name}' 怪物信息时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取地图怪物信息失败: {str(e)}"}), 500

@app.route('/api/monsters')
def get_monsters():
    """获取所有怪物列表"""
    logger.info("获取所有怪物列表")
    try:
        if not global_drop_rate_db:
            logger.error("爆率数据库未初始化，无法获取怪物列表")
            return jsonify({"error": "爆率数据库未初始化"}), 500
        
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        
        # 从新的爆率数据库获取怪物列表
        conn = sqlite3.connect(global_db_manager.db_path)
        cursor = conn.cursor()
        
        query = "SELECT DISTINCT monster_name FROM drop_rate_stats ORDER BY monster_name"
        logger.info(f"执行SQL查询: {query}")
        
        cursor.execute(query)
        monsters = [row[0] for row in cursor.fetchall()]
        conn.close()
        logger.info(f"成功获取怪物列表，共 {len(monsters)} 个怪物")
        return jsonify(monsters)
    except Exception as e:
        logger.error(f"获取怪物列表时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取怪物列表失败: {str(e)}"}), 500

@app.route('/api/monster/<monster_name>')
def get_monster_info(monster_name):
    """获取指定怪物的信息"""
    logger.info(f"获取怪物 '{monster_name}' 的信息")
    try:
        if not global_drop_rate_db:
            logger.error("爆率数据库未初始化，无法获取怪物信息")
            return jsonify({"error": "爆率数据库未初始化"}), 500
        
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        
        conn = sqlite3.connect(global_db_manager.db_path)
        cursor = conn.cursor()
        
        # 获取怪物爆出物品（从新的爆率数据库）
        query1 = '''
            SELECT item_name, rate_breakdown, total_rate_numerator, total_rate_denominator
            FROM drop_rate_stats WHERE monster_name = ?
            ORDER BY total_rate_numerator DESC, total_rate_denominator ASC
        '''
        logger.info(f"执行SQL查询1: {query1}")
        logger.info(f"查询参数: monster_name = {monster_name}")
        
        cursor.execute(query1, (monster_name,))
        items = []
        for row in cursor.fetchall():
            item_name, rate_breakdown, numerator, denominator = row
            
            # 处理爆率显示逻辑
            # 如果rate_breakdown包含多个爆率（如"1/1, 1/31"），说明有多个来源
            # 对于Child和Call格式，应该只显示最终计算后的爆率
            if ',' in rate_breakdown:
                # 检查是否来自Child或Call格式
                # 应该显示最终计算后的爆率，即分母较大的那个（1/31）
                rates = [rate.strip() for rate in rate_breakdown.split(',')]
                # 选择分母最大的爆率作为最终爆率
                final_rate = max(rates, key=lambda x: int(x.split('/')[1]) if '/' in x else 0)
                probability = final_rate
            else:
                probability = rate_breakdown
            
            items.append({
                'name': item_name,
                'probability': probability,
                'rate_numerator': numerator,
                'rate_denominator': denominator
            })
        
        # 获取怪物出现的地图
        query2 = '''
            SELECT DISTINCT map_name, map_alias, x, y, range_val, count, refresh_time
            FROM {} WHERE monster_name = ?
            ORDER BY map_alias
        '''.format(global_db_manager.map_table)
        logger.info(f"执行SQL查询2: {query2}")
        
        cursor.execute(query2, (monster_name,))
        maps = []
        for row in cursor.fetchall():
            maps.append({
                'map_name': row[0],
                'map_alias': row[1] or row[0],
                'x': row[2],
                'y': row[3],
                'range': row[4],
                'count': row[5],
                'refresh_time': row[6]
            })
        
        conn.close()
        logger.info(f"成功获取怪物 '{monster_name}' 的信息，共 {len(items)} 个物品，{len(maps)} 个地图")
        return jsonify({
            'items': items,
            'maps': maps
        })
    except Exception as e:
        logger.error(f"获取怪物 '{monster_name}' 信息时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取怪物信息失败: {str(e)}"}), 500

@app.route('/api/items')
def get_items():
    """获取所有物品列表"""
    logger.info("获取所有物品列表")
    try:
        if not global_drop_rate_db:
            logger.error("爆率数据库未初始化，无法获取物品列表")
            return jsonify({"error": "爆率数据库未初始化"}), 500
        
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        
        conn = sqlite3.connect(global_db_manager.db_path)
        cursor = conn.cursor()
        
        query = "SELECT DISTINCT item_name FROM drop_rate_stats ORDER BY item_name"
        logger.info(f"执行SQL查询: {query}")
        
        cursor.execute(query)
        items = [row[0] for row in cursor.fetchall()]
        conn.close()
        logger.info(f"成功获取物品列表，共 {len(items)} 个物品")
        return jsonify(items)
    except Exception as e:
        logger.error(f"获取物品列表时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取物品列表失败: {str(e)}"}), 500

@app.route('/api/item/<item_name>')
def get_item_info(item_name):
    """获取指定物品的信息"""
    logger.info(f"获取物品 '{item_name}' 的信息")
    try:
        if not global_drop_rate_db:
            logger.error("爆率数据库未初始化，无法获取物品信息")
            return jsonify({"error": "爆率数据库未初始化"}), 500
        
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        
        conn = sqlite3.connect(global_db_manager.db_path)
        cursor = conn.cursor()
        
        # 获取爆出该物品的怪物（从新的爆率数据库）
        query = '''
            SELECT monster_name, rate_breakdown, total_rate_numerator, total_rate_denominator
            FROM drop_rate_stats WHERE item_name = ?
            ORDER BY total_rate_numerator DESC, total_rate_denominator ASC
        '''
        logger.info(f"执行SQL查询: {query}")
        logger.info(f"查询参数: item_name = {item_name}")
        
        cursor.execute(query, (item_name,))
        monsters = []
        for row in cursor.fetchall():
            monster_name, rate_breakdown, numerator, denominator = row
            
            # 处理爆率显示逻辑
            # 如果rate_breakdown包含多个爆率（如"1/1, 1/31"），说明有多个来源
            # 对于Child和Call格式，应该只显示最终计算后的爆率
            if ',' in rate_breakdown:
                # 检查是否来自Child或Call格式
                # 应该显示最终计算后的爆率，即分母较大的那个（1/31）
                rates = [rate.strip() for rate in rate_breakdown.split(',')]
                # 选择分母最大的爆率作为最终爆率
                final_rate = max(rates, key=lambda x: int(x.split('/')[1]) if '/' in x else 0)
                probability = final_rate
            else:
                probability = rate_breakdown
            
            monsters.append({
                'name': monster_name,
                'probability': probability,
                'rate_numerator': numerator,
                'rate_denominator': denominator
            })
        
        conn.close()
        logger.info(f"成功获取物品 '{item_name}' 的信息，共 {len(monsters)} 个怪物")
        return jsonify({'monsters': monsters})
    except Exception as e:
        logger.error(f"获取物品 '{item_name}' 信息时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取物品信息失败: {str(e)}"}), 500

@app.route('/api/server-version')
def get_server_version():
    """获取服务端版本信息"""
    logger.info("获取服务端版本信息")
    try:
        if not global_db_manager:
            logger.error("数据库未初始化，无法获取服务端版本信息")
            return jsonify({"error": "数据库未初始化"}), 500
        
        logger.info(f"数据库管理器: {global_db_manager}")
        logger.info(f"数据库路径: {global_db_manager.db_path}")
        
        server_name = global_db_manager.get_server_name()
        logger.info(f"成功获取服务端版本信息: {server_name}")
        return jsonify({
            'server_name': server_name
        })
    except Exception as e:
        logger.error(f"获取服务端版本信息时发生错误: {str(e)}")
        logger.error(f"错误详情: {traceback.format_exc()}")
        return jsonify({"error": f"获取服务端版本信息失败: {str(e)}"}), 500 