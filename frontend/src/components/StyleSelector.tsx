import React from 'react'

interface StyleSelectorProps {
  selectedStyle: string
  onStyleSelect: (style: string) => void
  disabled?: boolean
}

const styles = [
  {
    id: 'HanWei',
    name: '汉魏三国',
    description: '古代中国风格，城池建筑，古典人物',
    image: 'https://picsum.photos/300/200?random=10'
  },
  {
    id: 'Fantasy3A',
    name: '3A魔幻',
    description: '史诗级游戏画面，高画质魔幻风格',
    image: 'https://picsum.photos/300/200?random=11'
  },
  {
    id: 'Anime',
    name: '日式动漫',
    description: '二次元动漫风格，可爱角色设计',
    image: 'https://picsum.photos/300/200?random=12'
  },
  {
    id: 'Modern',
    name: '现代都市',
    description: '现代城市生活，写实风格',
    image: 'https://picsum.photos/300/200?random=13'
  }
]

export function StyleSelector({ selectedStyle, onStyleSelect, disabled = false }: StyleSelectorProps) {
  return (
    <div className="grid grid-cols-2 gap-3">
      {styles.map((style) => (
        <div
          key={style.id}
          onClick={() => !disabled && onStyleSelect(style.id)}
          className={`border-2 rounded-lg overflow-hidden cursor-pointer transition-all ${
            selectedStyle === style.id 
              ? 'border-primary shadow-lg' 
              : 'border-gray-200 hover:border-gray-300'
          } ${disabled ? 'opacity-50 cursor-not-allowed' : ''}`}
        >
          <img
            src={style.image}
            alt={style.name}
            className="w-full h-24 object-cover"
          />
          <div className="p-3">
            <h3 className="font-semibold text-gray-800">{style.name}</h3>
            <p className="text-xs text-gray-500 mt-1">{style.description}</p>
          </div>
        </div>
      ))}
    </div>
  )
}