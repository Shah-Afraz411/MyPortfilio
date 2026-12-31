"use client";

import { motion } from "framer-motion";
import { SiPython, SiTensorflow, SiPytorch, SiFastapi, SiMongodb, SiDocker, SiNumpy, SiPandas, SiScikitlearn, SiKubernetes, SiGooglecloud, SiAmazonwebservices, SiGit } from "react-icons/si";
import { TbBrain, TbSql, TbRobot, TbCloud } from "react-icons/tb";

const skills = [
	{
		category: "AI / ML",
		icon: <TbBrain className="w-5 h-5" />,
		items: [
			{ name: "TensorFlow", icon: <SiTensorflow className="w-4 h-4" /> },
			{ name: "PyTorch", icon: <SiPytorch className="w-4 h-4" /> },
			{ name: "Agentic AI", icon: <TbRobot className="w-4 h-4" /> },
			{ name: "LangChain", icon: <TbBrain className="w-4 h-4" /> },
			{ name: "Scikit-learn", icon: <SiScikitlearn className="w-4 h-4" /> },
		],
	},
	{
		category: "Backend",
		icon: <SiFastapi className="w-5 h-5" />,
		items: [
			{ name: "Python", icon: <SiPython className="w-4 h-4" /> },
			{ name: "FastAPI", icon: <SiFastapi className="w-4 h-4" /> },
			{ name: "SQL", icon: <TbSql className="w-4 h-4" /> },
			{ name: "MongoDB", icon: <SiMongodb className="w-4 h-4" /> },
		],
	},
	{
		category: "Data & Tools",
		icon: <SiPandas className="w-5 h-5" />,
		items: [
			{ name: "Pandas", icon: <SiPandas className="w-4 h-4" /> },
			{ name: "NumPy", icon: <SiNumpy className="w-4 h-4" /> },
			{ name: "Docker", icon: <SiDocker className="w-4 h-4" /> },
			{ name: "Git", icon: <SiGit className="w-4 h-4" /> },
		],
	},
	{
		category: "Cloud & DevOps",
		icon: <TbCloud className="w-5 h-5" />,
		items: [
			{ name: "AWS", icon: <SiAmazonwebservices className="w-4 h-4" /> },
			{ name: "GCP", icon: <SiGooglecloud className="w-4 h-4" /> },
			{ name: "Kubernetes", icon: <SiKubernetes className="w-4 h-4" /> },
			{ name: "CI/CD", icon: <TbCloud className="w-4 h-4" /> },
		],
	},
];

export function SkillsCard() {
	return (
		<motion.div
			initial={{ opacity: 0, y: 20 }}
			animate={{ opacity: 1, y: 0 }}
			className="space-y-8"
		>
			<div>
				<h1 className="text-5xl md:text-6xl font-medium mb-2 tracking-tight">
					Skills
				</h1>
				<p className="text-lg text-muted-foreground">
					Technologies and tools I work with
				</p>
			</div>

			<div className="grid grid-cols-1 md:grid-cols-2 gap-8">
				{skills.map((skillGroup, idx) => (
					<motion.div
						key={skillGroup.category}
						initial={{ opacity: 0, y: 30 }}
						animate={{ opacity: 1, y: 0 }}
						transition={{ delay: idx * 0.1 }}
						className="p-6 rounded-xl bg-foreground/[0.02] border border-border hover:border-foreground/20 transition-colors"
					>
						<div className="flex items-center gap-3 mb-5">
							<div className="w-9 h-9 rounded-xl bg-foreground/5 flex items-center justify-center text-foreground/60">
								{skillGroup.icon}
							</div>
							<h3 className="text-lg font-medium text-muted-foreground">
								{skillGroup.category}
							</h3>
						</div>
						<div className="flex flex-wrap gap-2.5">
							{skillGroup.items.map((item) => (
								<span
									key={item.name}
									className="inline-flex items-center gap-2.5 px-4 py-2 rounded-full bg-foreground/5 border border-border hover:border-foreground/30 transition-colors text-base font-medium"
								>
									<span className="text-foreground/50">{item.icon}</span>
									{item.name}
								</span>
							))}
						</div>
					</motion.div>
				))}
			</div>
		</motion.div>
	);
}
